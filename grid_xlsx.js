// One worksheet, inline text (never formulas), typed numbers and dates.
// Use stored ZIP entries so local exports need no network or external scripts.
function gridWorkbook(values, dates) {
    if (values.length > 1048576 || values[0].length > 16384) {
        throw Error("Excel sheet limit exceeded. Choose fewer rows or columns.");
    }
    const main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main";
    const rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";
    const types = "application/vnd.openxmlformats-officedocument.spreadsheetml";
    const relationships = entries =>
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
        entries.map(([kind, path], i) =>
            `<Relationship Id="r${i}" Type="${rel}/${kind}" Target="${path}"/>`
        ).join("") + "</Relationships>";

    function cell(value, kind) {
        if (value == null) return "<c/>";
        if (typeof value === "number") return `<c><v>${value}</v></c>`;
        if (typeof value === "boolean") return `<c t="b"><v>${+value}</v></c>`;
        const text = String(value);
        if (kind) {
            // Interpret naive timestamps as wall time and normalize offsets to UTC.
            // Pandas emits up to nine fractional digits. Date.parse only
            // guarantees three, and Excel exports use millisecond precision.
            let iso = text.replace(" ", "T").replace(/(\.\d{3})\d+/, "$1");
            if (iso.includes("T") && !/(Z|[+-]\d\d:\d\d)$/.test(iso)) iso += "Z";
            const serial = Date.parse(iso) / 86400000 + 25569;
            if (serial >= 2 && serial < 2958466) {
                const style = kind === "date" ? 1 : 2;
                return `<c s="${style}"><v>${serial < 61 ? serial - 1 : serial}</v></c>`;
            }
        }
        if (text.length > 32767) throw Error("Cell exceeds Excel's text limit.");
        const escaped = text.replace(/_x[0-9a-f]{4}_/gi, s => "_x005F" + s)
            .replace(/[\x00-\x08\x0B\x0C\x0E-\x1F\uFFFE\uFFFF]/g, "")
            .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
            .replaceAll("\r", "&#13;");
        return `<c t="inlineStr"><is><t xml:space="preserve">${escaped}</t></is></c>`;
    }
    const rows = values.map((row, i) =>
        "<row>" + row.map((v, j) => cell(v, i && dates[j])).join("") + "</row>"
    ).join("");
    const files = {
        "[Content_Types].xml": `<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
            <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
            <Override PartName="/xl/workbook.xml" ContentType="${types}.sheet.main+xml"/>
            <Override PartName="/xl/styles.xml" ContentType="${types}.styles+xml"/>
            <Override PartName="/xl/worksheets/sheet1.xml" ContentType="${types}.worksheet+xml"/>
        </Types>`,
        "_rels/.rels": relationships([["officeDocument", "xl/workbook.xml"]]),
        "xl/workbook.xml": `<workbook xmlns="${main}" xmlns:r="${rel}">
            <sheets><sheet name="Data" sheetId="1" r:id="r0"/></sheets></workbook>`,
        "xl/_rels/workbook.xml.rels": relationships([
            ["worksheet", "worksheets/sheet1.xml"], ["styles", "styles.xml"]
        ]),
        "xl/styles.xml": `<styleSheet xmlns="${main}">
            <numFmts count="2"><numFmt numFmtId="164" formatCode="yyyy-mm-dd"/>
            <numFmt numFmtId="165" formatCode="yyyy-mm-dd hh:mm:ss"/></numFmts>
            <fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>
            <fills count="2"><fill><patternFill patternType="none"/></fill>
            <fill><patternFill patternType="gray125"/></fill></fills>
            <borders count="1"><border/></borders>
            <cellStyleXfs count="1"><xf numFmtId="0"/></cellStyleXfs>
            <cellXfs count="3"><xf numFmtId="0"/><xf numFmtId="164" applyNumberFormat="1"/>
            <xf numFmtId="165" applyNumberFormat="1"/></cellXfs>
            <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
        </styleSheet>`,
        "xl/worksheets/sheet1.xml": `<worksheet xmlns="${main}">
            <sheetFormatPr defaultColWidth="21" defaultRowHeight="15"/>
            <sheetData>${rows}</sheetData></worksheet>`
    };

    const encoder = new TextEncoder();
    const local = [], directory = [];
    let offset = 0, directorySize = 0;
    const crcTable = Array.from({length: 256}, (_, n) => {
        for (let i = 0; i < 8; i++) n = (n >>> 1) ^ ((n & 1) ? 0xedb88320 : 0);
        return n;
    });
    for (const [path, xml] of Object.entries(files)) {
        const name = encoder.encode(path), data = encoder.encode(xml);
        let crc = -1;
        for (const byte of data) crc = (crc >>> 8) ^ crcTable[(crc ^ byte) & 255];
        const entry = new DataView(new ArrayBuffer(30));
        entry.setUint32(0, 0x04034b50, true);
        entry.setUint16(4, 20, true);
        entry.setUint16(12, 33, true); // 1980-01-01
        entry.setUint32(14, ~crc, true);
        entry.setUint32(18, data.length, true);
        entry.setUint32(22, data.length, true);
        entry.setUint16(26, name.length, true);
        local.push(entry, name, data);
        const index = new DataView(new ArrayBuffer(46));
        index.setUint32(0, 0x02014b50, true);
        index.setUint16(4, 20, true);
        new Uint8Array(index.buffer).set(new Uint8Array(entry.buffer, 4), 6);
        index.setUint32(42, offset, true);
        directory.push(index, name);
        offset += entry.byteLength + name.length + data.length;
        directorySize += index.byteLength + name.length;
    }
    const end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true);
    end.setUint16(8, directory.length / 2, true);
    end.setUint16(10, directory.length / 2, true);
    end.setUint32(12, directorySize, true);
    end.setUint32(16, offset, true);
    return new Blob([...local, ...directory, end], {type: types + ".sheet"});
}

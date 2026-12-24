"""Default local styles and theme icons shared by both setup commands."""

from __future__ import annotations

from pathlib import Path


def create_static_files(base: Path) -> None:
    """Supply the default styles and icons without replacing custom files."""

    def write_missing(path: Path, content: str) -> None:
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    # Create base.css
    base_css = """@import url("tabs.css");

/* Override monospace for code blocks */
pre, code {
    font-family: monospace !important;
}

html, body {
    font-family: Arial;
    border-collapse: collapse;
}

pre,
pre code,
code,
codehilite,
.codehilite code {
    font-family: monospace !important;
    font-style: normal;
    font-weight: normal;
}

.mono {
    font-family: monospace;
}

.base {
    border: 1px solid silver;
}

.red {
    color: red;
}

.icon {
    height: 30px;
    width: 30px;
    cursor: pointer;
}

#themeDiv {
    display: flex;
    gap: 5px;
}

#themeDiv > div {
    align-self: center;
}
"""
    write_missing(base / "static" / "base.css", base_css)

    # Create tabs.css (minimal)
    tabs_css = """/* Tab styles */
.tab-container {
    display: flex;
    border-bottom: 1px solid #ccc;
}

.tab {
    padding: 10px 20px;
    cursor: pointer;
    border: 1px solid transparent;
}

.tab:hover {
    background-color: #f0f0f0;
}

.tab.active {
    border: 1px solid #ccc;
    border-bottom: 1px solid white;
    margin-bottom: -1px;
}
"""
    write_missing(base / "static" / "tabs.css", tabs_css)

    # Create theme CSS files
    system_css = """@import url("./light.css") (prefers-color-scheme: light);
@import url("./dark.css") (prefers-color-scheme: dark);
"""
    write_missing(base / "static" / "themes" / "system.css", system_css)

    light_css = """body {
    /* background-color: white; */
    /* color: black; */
}
"""
    write_missing(base / "static" / "themes" / "light.css", light_css)

    dark_css = """body {
    background-color: #111;
    color: #ddd;
    --dark-white: #ccc4c4;
}

a {
    color: #809fff;
}

a:visited {
    color: #8c61f1;
}

select {
    background-color: #444;
    border: 1px solid #666;
    border-radius: 2px;
    color: #ddd;
}

button {
    background-color: #444;
    border: 1px solid #666;
    border-radius: 2px;
    color: #ddd;
    cursor: pointer;
}

/* Invert theme icon for visibility */
#themeButton {
    filter: invert(1);
}
"""
    write_missing(base / "static" / "themes" / "dark.css", dark_css)

    # Create theme SVG assets
    system_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">\n'
        '  <circle cx="12" cy="12" r="4" fill="currentColor"/>\n'
        '  <path d="M12 2v2m0 16v2M4 12H2m20 0h-2m-2.93-7.07l-1.41 '
        "1.41m-9.9 9.9l-1.41 1.41m0-12.73l1.41 1.41m9.9 9.9l1.41 "
        '1.41" stroke="currentColor" stroke-width="2" fill="none"/>\n'
        "</svg>"
    )
    write_missing(base / "static" / "assets" / "system-mode.svg", system_svg)

    light_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">\n'
        '  <circle cx="12" cy="12" r="5" fill="currentColor"/>\n'
        '  <path d="M12 1v3m0 16v3M4.22 4.22l2.12 2.12m11.32 '
        "11.32l2.12 2.12M1 12h3m16 0h3M4.22 "
        '19.78l2.12-2.12m11.32-11.32l2.12-2.12" stroke="currentColor" '
        'stroke-width="2" fill="none"/>\n'
        "</svg>"
    )
    write_missing(base / "static" / "assets" / "light-mode.svg", light_svg)

    dark_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" fill="currentColor"/>
</svg>"""
    write_missing(base / "static" / "assets" / "dark-mode.svg", dark_svg)

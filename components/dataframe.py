"""flapi/components/dataframe.py

DataFrame component for displaying data as JQX grids.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Literal

import numpy as np
import pandas as pd

from ionbus_flapi.components.base import BaseComponent
from ionbus_flapi.components.downloads import FORMATS, SCOPES, GridDownloads
from ionbus_flapi.errors import NoContextError
from ionbus_flapi.event_stream import EventStreamTypes
from ionbus_flapi.request import get_request_context
from ionbus_flapi.verification import (
    MAX_SAFE_INTEGER,
    frame_checksum,
    frame_records,
)
from ionbus_utils.enumerate import Enumerate
from ionbus_utils.general import multiline_comma_join

if TYPE_CHECKING:
    from ionbus_flapi.page import FlapiPage

# Matches {column_name} placeholders in ClickHook templates.
HOOK_PLACEHOLDER_RE = re.compile(r"\{(\w+)\}")


@dataclass
class ClickHook:
    """Per-cell click hook for FrameComponent.

    template: URL template with {column_name} placeholders. Values are
        URL-encoded (encodeURIComponent) on the client at click time.
        Placeholders are treated as query-value substitutions; for URL
        path segments, build the URL via a computed column.
    target: The HTML target= for the link. Either a named iframe (loads
        into that iframe; falls back to a new named window if no such
        iframe exists), or `_blank` for an always-new window. Required.
    on: Which click gesture triggers this hook. "single" or "double",
        not both. Different hooks in the same grid may use different
        click types; the framework disambiguates via a ~250ms timer on
        single clicks when a double-click hook is also possible on that
        cell.
    """

    template: str
    target: str
    on: Literal["single", "double"] = "single"

    def __post_init__(self) -> None:
        if self.on not in ("single", "double"):
            raise ValueError(
                f"ClickHook.on must be 'single' or 'double', got "
                f"{self.on!r}"
            )

    def placeholders(self) -> set[str]:
        return set(HOOK_PLACEHOLDER_RE.findall(self.template))


def _normalize_column_hooks(
    column_hooks: dict[str, Any] | None,
) -> dict[str, list[ClickHook]]:
    """Coerce column_hooks values into lists of ClickHook.

    Accepts either a single ClickHook or a list/tuple per column. Within a
    column, two hooks with the same `on` value is a configuration error
    (the second would never fire) and is caught here.
    """
    if not column_hooks:
        return {}
    out: dict[str, list[ClickHook]] = {}
    for col, val in column_hooks.items():
        if isinstance(val, ClickHook):
            out[col] = [val]
        elif isinstance(val, (list, tuple)):
            for i, item in enumerate(val):
                if not isinstance(item, ClickHook):
                    raise TypeError(
                        f"column_hooks[{col!r}][{i}] must be a ClickHook, "
                        f"got {type(item).__name__}"
                    )
            out[col] = list(val)
        else:
            raise TypeError(
                f"column_hooks[{col!r}] must be a ClickHook or list of "
                f"ClickHook, got {type(val).__name__}"
            )
    return out


def _validate_hooks(
    row_hook: ClickHook | None,
    column_hooks: dict[str, list[ClickHook]],
    columns: list[str],
) -> None:
    """Validate ClickHook templates against the dataframe's columns.

    Raises ValueError listing every problem found in one pass.
    """
    column_set = set(columns)
    problems: list[str] = []

    bad_keys = sorted(set(column_hooks) - column_set)
    if bad_keys:
        problems.append(
            f"column_hooks references columns not in dataframe: {bad_keys}"
        )

    # No two hooks on the same column may share a click type — the second
    # one would shadow the first and never fire.
    for col, hooks in column_hooks.items():
        seen: set[str] = set()
        dupes: set[str] = set()
        for h in hooks:
            if h.on in seen:
                dupes.add(h.on)
            seen.add(h.on)
        if dupes:
            problems.append(
                f"column_hooks[{col!r}] has multiple hooks with on="
                f"{sorted(dupes)}"
            )

    missing_placeholders: set[str] = set()
    if row_hook is not None:
        missing_placeholders |= row_hook.placeholders() - column_set
    for hooks in column_hooks.values():
        for h in hooks:
            missing_placeholders |= h.placeholders() - column_set
    if missing_placeholders:
        problems.append(
            f"ClickHook templates reference unknown columns: "
            f"{sorted(missing_placeholders)}"
        )

    if problems:
        raise ValueError("; ".join(problems))

NP_FLOAT_TYPE = np.dtype("float64")
NP_INT_TYPE = np.dtype("int64")

# Regex for matching JQX column format specifiers
JQX_FORMAT_RE = re.compile(r"^(\w)(\d+)$")

# Javascript strftime dictionary
JS_ST_DICT = {
    re.compile(r"mm(.)dd(.)yyyy", re.IGNORECASE): r"%m\1%d\2%Y",
    re.compile(r"yyyy(.?)mm(.?)dd", re.IGNORECASE): r"%Y\1%m\2%d",
    re.compile(r"mm(.)dd(.)yy", re.IGNORECASE): r"%m\1%d\2%y",
    re.compile(r"yy(.?)mm(.?)dd", re.IGNORECASE): r"%y\1%m\2%d",
}

SELECTION_MODES = Enumerate(
    {
        "NONE": "none",
        "SINGLE_CELL": "singlecell",
        "SINGLE_ROW": "singlerow",
        "MULTIPLE_CELLS_EXTENDED": "multiplecellsextended",
    }
)


def cleanup_frame_values_for_js(val: Any) -> str | Any | None:
    """Converts a Python variable to a JSON-safe value."""
    if pd.isna(val):
        return None
    if isinstance(val, (dt.date, dt.datetime, pd.Timestamp, np.datetime64)):
        return str(val)
    return val


def guess_width_for_column(
    col_name: str,
    series: pd.Series,
    format_val: str | None = None,
    factor: int = 8,
    max_width: int | None = None,
) -> int:
    """Gets the approximate visual width, in pixels, for a grid column."""

    def _formatted_value_for_width(
        value: Any,
        format_val: str | None = None,
        factor: int = 10,
    ) -> int:
        """Returns the approximate screen width, in pixels, of a value."""
        if value is None:
            return 0

        additional = 0
        if isinstance(
            value, (dt.date, dt.datetime, pd.Timestamp, np.datetime64)
        ):
            value = str(value)
        elif not isinstance(value, str):
            # we think this is a number
            digits = 0
            if format_val is not None:
                match = JQX_FORMAT_RE.search(format_val)
                if match:
                    letter = match.group(1)
                    digits = int(match.group(2))
                    if letter.lower() in {"c", "p"}:
                        additional = 1
            value = "{:,.{digits}f}".format(value, digits=digits)
        return int((len(value) + additional) * factor)

    max_col_width = max(
        series.map(
            lambda x: _formatted_value_for_width(x, format_val, factor)
        ).max(),
        len(col_name) * factor,
    )
    if pd.isna(max_col_width):
        max_col_width = 100
    if max_width:
        max_col_width = min(max_width, max_col_width)
    return int(max_col_width)


def get_javascript_aggregation(label_str: str | None = None) -> str:
    """Returns the JavaScript code to aggregate a column."""
    if label_str:
        return f""", aggregates: ['sum'],
                    aggregatesrenderer: function (aggregates) {{
                        return `<div class="totalcell"
                            style="position: relative; margin: 4px;
                            overflow: hidden;">{label_str}</div>`;
                    }}"""
    return """, aggregates: ['sum'],
                aggregatesrenderer: function (aggregates) {
                    return renderAggregates(aggregates);
                }"""


_CLICK_HOOK_JS_TEMPLATE = r"""
            // Click hook setup for grid: __FLAPI_GRID_ID__
            window.FLAPI_GRID_HOOKS = window.FLAPI_GRID_HOOKS || {};
            window.FLAPI_GRID_HOOKS[__FLAPI_GRID_NAME__] = __FLAPI_HOOKS_JSON__;
            (function() {
                var HOOKS = window.FLAPI_GRID_HOOKS[__FLAPI_GRID_NAME__];
                var pendingClick = null;
                var DOUBLE_CLICK_DELAY_MS = 250;
                var $grid = $("#grid__FLAPI_GRID_ID__");

                function resolveHook(event, clickType) {
                    var col = event.args.column.datafield;
                    var colHooks = HOOKS.columns ? HOOKS.columns[col] : undefined;
                    if (colHooks) {
                        for (var i = 0; i < colHooks.length; i++) {
                            if (colHooks[i].on === clickType) return colHooks[i];
                        }
                    }
                    if (HOOKS.row && HOOKS.row.on === clickType) return HOOKS.row;
                    return null;
                }

                function fillAndOpen(hook, rowData) {
                    var url = hook.template.replace(/\{(\w+)\}/g, function(_, n) {
                        var v = rowData[n] != null ? rowData[n] : "";
                        return encodeURIComponent(v);
                    });
                    window.open(url, hook.target);
                }

                function getRowData(event) {
                    // JQX cellclick passes args.rowindex (numeric) and
                    // args.row (metadata object). getrowdata wants the
                    // numeric index.
                    return $grid.jqxGrid("getrowdata", event.args.rowindex);
                }

                function anyHookOn(clickType) {
                    if (HOOKS.row && HOOKS.row.on === clickType) return true;
                    if (HOOKS.columns) {
                        for (var k in HOOKS.columns) {
                            var list = HOOKS.columns[k];
                            for (var i = 0; i < list.length; i++) {
                                if (list[i].on === clickType) return true;
                            }
                        }
                    }
                    return false;
                }

                if (anyHookOn("single")) {
                    $grid.on("cellclick", function(event) {
                        // Timer resets on every click; the wait is measured
                        // from the LAST click. Intentional — dblclick fires
                        // right after the second click, so this gives it
                        // room to land.
                        if (pendingClick) clearTimeout(pendingClick);
                        var hook = resolveHook(event, "single");
                        if (!hook) return;
                        var rowData = getRowData(event);
                        if (resolveHook(event, "double")) {
                            pendingClick = setTimeout(function() {
                                fillAndOpen(hook, rowData);
                                pendingClick = null;
                            }, DOUBLE_CLICK_DELAY_MS);
                        } else {
                            fillAndOpen(hook, rowData);
                        }
                    });
                }
                if (anyHookOn("double")) {
                    $grid.on("celldoubleclick", function(event) {
                        if (pendingClick) {
                            clearTimeout(pendingClick);
                            pendingClick = null;
                        }
                        var hook = resolveHook(event, "double");
                        if (hook) fillAndOpen(hook, getRowData(event));
                    });
                }
            })();
"""


_PACKAGE = Path(__file__).parents[1]
_SHARED_JS = (_PACKAGE / "grid_shared.js").read_text(encoding="utf-8")
_GRID_EDIT_JS = (_PACKAGE / "grid_edit.js").read_text(encoding="utf-8")
_GRID_SETTINGS_JS = (_PACKAGE / "grid_settings.js").read_text(encoding="utf-8")


_GRID_SETTINGS = (
    "column_order", "column_widths", "column_visibility",
    "sorting", "filters", "page_size",
)


def _settings_names(value, key, name):
    if key is not None and (not isinstance(key, str) or not key.strip()):
        raise ValueError("settings_key must be a nonempty string")
    if value is False:
        return ()
    if not isinstance(name, str) or not name.strip():
        raise ValueError("save_settings requires an explicit nonempty grid name")
    if value is True:
        return _GRID_SETTINGS
    if not isinstance(value, (list, tuple)) or not value or any(
        item not in _GRID_SETTINGS for item in value
    ):
        raise ValueError(f"save_settings must be a bool or a list of {_GRID_SETTINGS}")
    return tuple(dict.fromkeys(value))


class FrameComponent(BaseComponent):
    """JQX Grid component for displaying pandas DataFrames."""

    class_name: ClassVar[str] = "FrameComponent"
    server_paged: ClassVar[bool] = False
    default_treegrid_parent: ClassVar[str] = "tg_parent"
    default_treegrid_key: ClassVar[str] = "tg_key"

    frame: pd.DataFrame
    column_header_height: int | float | None = None
    default_sort_column: str | None = None
    editable: bool = False
    expand_column: str | None = None
    expand_tier: int | None = None
    filterable: bool | None = False
    grid_height: int | None = None
    grid_width: int | str | None = None
    two_axis_scroll: bool = False
    page_size: int | None = None
    page_size_options: list[int] | None = None
    selection_mode: str = "singlerow"
    show_headers: bool = True
    sortable: bool | None = None
    reorderable: bool = True
    sort_direction: str = "asc"
    # tree grid settings
    treegrid_key: str | None = None
    treegrid_parent: str | None = None
    treegrid_expand: int = 0
    treegrid_filter_mode: str = "simple"
    is_treegrid: bool = False
    treegrid_level_col: str = "_level"
    # Format settings
    format_dict: dict[str, dict[str, Any]]
    format_number_tuples: list[tuple[str, str]]
    format_tuples: list[tuple[str, str]]
    sum_columns: list[str]
    # Click hook settings (column_hooks normalized to list-per-column at init)
    row_hook: ClickHook | None = None
    column_hooks: dict[str, list[ClickHook]]

    def __init__(
        self,
        frame: pd.DataFrame,
        page: FlapiPage | None = None,
        name: str | int = "",
        **kwargs: Any,
    ):
        self.settings_key = kwargs.pop("settings_key", None)
        self.save_settings = _settings_names(
            kwargs.pop("save_settings", False), self.settings_key, name
        )
        self.downloads = None
        if kwargs.pop("downloads", False):
            self.downloads = GridDownloads(
                frame,
                kwargs.pop("download_formats", FORMATS),
                kwargs.pop("download_scopes", SCOPES),
            )
        self.save_endpoint = kwargs.pop("save_endpoint", None)
        self.save_timeout = kwargs.pop("save_timeout", 30)
        self.save_mode = kwargs.pop("save_mode", "changed_rows")
        self.update_id = kwargs.pop("update_id", None)
        self.verify_key = kwargs.pop("verify_key", None)
        self.revision = kwargs.pop("revision", 0)
        self.collaborative = kwargs.pop("collaborative", False)
        self.cell_history = kwargs.pop("cell_history", [])
        self.format_dict = kwargs.pop("format_dict", {})
        self.format_number_tuples = kwargs.pop("format_number_tuples", [])
        self.format_tuples = kwargs.pop("format_tuples", [])
        self.sum_columns = kwargs.pop("sum_columns", [])
        self.row_hook = kwargs.pop("row_hook", None)
        self.column_hooks = _normalize_column_hooks(
            kwargs.pop("column_hooks", None)
        )

        # Set attributes from kwargs
        for key in [
            "column_header_height", "default_sort_column", "editable",
            "expand_column", "expand_tier", "filterable", "grid_height",
            "grid_width", "two_axis_scroll", "page_size", "page_size_options",
            "selection_mode",
            "show_headers", "sortable", "reorderable", "sort_direction",
            "treegrid_key", "treegrid_parent", "treegrid_expand",
            "treegrid_filter_mode", "is_treegrid", "treegrid_level_col",
        ]:
            if key in kwargs:
                setattr(self, key, kwargs.pop(key))

        super().__init__(page, name, **kwargs)

        # Handle treegrid settings
        if self.treegrid_key or self.treegrid_parent or self.is_treegrid:
            if not self.treegrid_key or not self.treegrid_parent:
                self.treegrid_key = self.default_treegrid_key
                self.treegrid_parent = self.default_treegrid_parent
            self.is_treegrid = True
        if self.save_settings and self.is_treegrid:
            raise ValueError("Saved settings require a flat jqxGrid")
        if self.downloads and self.is_treegrid:
            raise ValueError("Downloads require a flat jqxGrid")
        if self.two_axis_scroll and self.is_treegrid:
            raise ValueError("two_axis_scroll requires a regular jqxGrid")
        if self.editable and self.is_treegrid:
            raise RuntimeError(
                "Editable tree grids are not supported in FrameComponent"
            )

        self._validate_save_options(frame)

        self.frame = self._prepare_frame(frame, name)

        # Validate click hooks against actual dataframe columns.
        if self.row_hook is not None or self.column_hooks:
            if self.is_treegrid:
                raise RuntimeError(
                    "Click hooks (row_hook / column_hooks) are not "
                    "currently supported on tree grids."
                )
            _validate_hooks(
                self.row_hook,
                self.column_hooks,
                list(self.frame.columns),
            )

    def _prepare_frame(self, frame: pd.DataFrame, name: str | int) -> pd.DataFrame:
        # Clean up frame values for JavaScript
        # Use applymap for pandas < 2.1, map for pandas >= 2.1
        if self.verify_key is not None:
            if not isinstance(name, str) or not name:
                raise ValueError(
                    "Verified grids require an explicit string name"
                )
            if self.is_treegrid or (self.editable and not self.collaborative):
                raise ValueError(
                    "Verification requires a read-only flat grid"
                )
            if type(self.revision) is not int or not (
                0 <= self.revision <= MAX_SAFE_INTEGER
            ):
                raise ValueError("Invalid initial revision")
            return frame.copy()
        elif self.save_endpoint:
            return frame.copy()
        elif hasattr(frame, "map"):
            return frame.map(cleanup_frame_values_for_js)
        return frame.applymap(cleanup_frame_values_for_js)

    def _validate_save_options(self, frame: pd.DataFrame) -> None:
        if self.collaborative and (
            not self.save_endpoint
            or not self.verify_key
            or self.verify_key != self.update_id
            or self.save_mode == "all_rows"
        ):
            raise ValueError(
                "Collaborative saves require matching verify_key and "
                "update_id, a save_endpoint and changed_rows or immediate"
            )
        if self.save_endpoint is None:
            return
        if (
            not self.editable
            or not isinstance(self.save_endpoint, str)
            or not self.save_endpoint.strip()
        ):
            raise ValueError(
                "Saving requires editable=True and a save_endpoint URL"
            )
        if type(self.save_timeout) not in (float, int) or not (
            0.001 <= self.save_timeout <= 2_147_483
        ):
            raise ValueError("save_timeout must be a positive number of seconds")
        if self.save_mode not in ("changed_rows", "all_rows", "immediate"):
            raise ValueError("Invalid grid save_mode")
        if (
            not self.update_id
            or self.update_id not in frame.columns
            or not frame.columns.is_unique
        ):
            raise ValueError("Specify update_id with a unique key column")
        ids = frame[self.update_id].tolist()
        if not all(
            isinstance(v, str)
            or (type(v) is int and abs(v) <= MAX_SAFE_INTEGER)
            for v in ids
        ) or len(set(ids)) != len(ids):
            raise ValueError(
                "Grid IDs must be unique strings or safe integers"
            )

    def get_html(self) -> str:
        # jqWidgets tests both offsets before creating columns. An empty
        # auto-height host otherwise has no height to observe before binding.
        grid = f'<div id="grid{self.name}" style="min-height:1px"></div>'
        if not self.save_endpoint:
            return grid
        buttons = (
            "Save each edit automatically"
            if self.save_mode == "immediate"
            else '<button type="button" class="grid-save" disabled>Save</button> '
            '<button type="button" class="grid-cancel" disabled>Cancel</button>'
        )
        return (
            "<style>.flapi-pending{box-shadow:inset 0 -3px #d59315!important}"
            ".flapi-invalid{box-shadow:inset 0 0 0 2px #d23448!important}"
            ".flapi-edits{margin:.7em 0;display:flex;align-items:center;gap:.6em}"
            "</style>"
            f'<div class="flapi-edits">{buttons}<output role="status"></output></div>'
            + grid
        )

    def _editor_js(self) -> str:
        stream = self.page.stream if self.page is not None else None
        if self.collaborative:
            if not stream or stream[0].include_pause:
                raise ValueError(
                    "Collaborative grids require include_pause=False"
                )
            if not stream[0].modes & EventStreamTypes.GRID:
                raise ValueError("Collaborative grids need GRID stream events")
        elif stream:
            raise ValueError("Grid saves cannot be combined with live streaming")
        options = {
            "timeout": round(self.save_timeout * 1000),
            "key": self.update_id,
            "mode": self.save_mode,
            "endpoint": self.save_endpoint,
            "columns": [
                col
                for col in self.frame.columns
                if col != self.update_id
                and self.format_dict.get(col, {}).get("editable", True)
            ],
        }
        editor = _GRID_EDIT_JS
        if self.collaborative:
            editor = _SHARED_JS
            options.update(
                history=self.cell_history,
                name=self.name,
                revision=self.revision,
            )
        settings = json.dumps(options).replace("<", r"\u003c")
        return (
            f"const edits{self.name} = ({editor})("
            f'$("#grid{self.name}"), window.data{self.name}, {settings});'
        )

    def set_requirements(self) -> None:
        if self.page is None:
            return
        # Set jqx_headers if page supports it
        if hasattr(self.page, "jqx_headers"):
            self.page.jqx_headers = True

    def get_document_ready_js(self) -> str:  # noqa: C901, PLR0912, PLR0915
        """Generate JavaScript for the JQX grid."""
        verification_js = ""
        if self.verify_key is not None:
            if (
                self.page
                and self.page.stream
                and self.page.stream[0].snapshot_feed
            ):
                raise ValueError(
                    "Verified and collaborative grids require incremental feeds"
                )
            data = frame_records(self.frame)
            snapshot = {
                "GridName": self.name,
                "UpdateId": self.verify_key,
                "Columns": list(self.frame.columns),
                "Revision": self.revision,
                **frame_checksum(self.frame, key=self.verify_key),
            }
            metadata = json.dumps(snapshot).replace("<", r"\u003c")
            verification_js = (
                "window.flapiSnapshots = window.flapiSnapshots || [];"
                f"window.flapiSnapshots.push({metadata});"
            )
        else:
            data = (
                frame_records(self.frame) if self.save_endpoint
                else self.frame.to_dict(orient="records")
            )
        data_fields = []

        # All tables with aggregated columns should be sortable
        if self.sortable is None:
            self.sortable = len(self.sum_columns) > 0

        columns = []
        dropdown_fields = ""
        total_width = 0

        show_aggregates = len(self.sum_columns) > 0
        first_column = True
        override_filter = False
        if self.filterable is None and np.any(
            [
                True
                for i in self.format_dict.values()
                if i.get("filterable") is not None
            ]
        ):
            self.filterable = True
            override_filter = True

        # Loop over each column
        for col in self.frame.columns:
            if col == self.treegrid_level_col:
                continue
            series = self.frame[col]
            format_val = None
            extra = ""
            if series.dtype in {NP_FLOAT_TYPE, NP_INT_TYPE}:
                type_str = "number"
                format_val = "F0"
                extra = ", cellsalign:'right'"
                number = "Number"
            else:
                type_str = "string"
                number = ""
            row_format = self.format_dict.get(col, {})
            pretty = row_format.get("name", col)
            format_val = row_format.get("format", format_val)
            format_val = row_format.get("cellsformat", format_val)

            # Force number if column format specified
            if (
                type_str == "string"
                and format_val
                and JQX_FORMAT_RE.search(format_val)
            ):
                type_str = "number"
                extra = ", cellsalign:'right'"
                number = "Number"

            width = row_format.get(
                "width", guess_width_for_column(col, series, format_val)
            )
            if format_val:
                extra += f', cellsformat:"{format_val}"'
            if row_format.get("hidden", False):
                extra += ", hidden: true"
            if row_format.get("pinned", False):
                extra += ", pinned: true"
            if align := row_format.get("align"):
                extra += f", align:'{align}'"
            if cellsalign := row_format.get("cellsalign"):
                extra += f", cellsalign:'{cellsalign}'"
            if columntype := row_format.get("columntype"):
                extra += f", columntype:'{columntype}'"
            if self.save_endpoint and col == self.update_id:
                extra += ", editable: false"
            elif (coledit := row_format.get("editable")) is not None:
                extra += f", editable: {str(coledit).lower()}"
            if self.save_endpoint:
                extra += f", cellbeginedit: edits{self.name}.canEdit"
            if col in self.sum_columns:
                extra += get_javascript_aggregation(
                    row_format.get("overrideTotal")
                )
            elif show_aggregates and first_column:
                extra += get_javascript_aggregation("Total")
            if not row_format.get("filterable", not override_filter):
                extra += ", filterable: false"

            # Handle dropdown fields
            if columntype in {"dropdownlist", "combobox"}:
                columnfields = row_format.get("columnfields", [])
                all_values = ""
                for value in columnfields:
                    all_values += f'{{ value: "{value}" }},'
                colname = col.replace(" ", "")
                dropdown_fields += f"""
                var dropdown{colname}{self.name} =
                    new $.jqx.dataAdapter([{all_values}],
                    {{autoBind: true}});"""
                if columntype == "combobox":
                    extra += f""",
                    createeditor: function (row, value, editor) {{
                        editor.jqxComboBox({{
                            source: dropdown{colname}{self.name},
                            showArrow: false,
                            displayMember: 'value',
                            valueMember: 'value',
                            autoDropDownHeight: true
                        }});
                    }}"""
                else:
                    extra += f""",
                    createeditor: function (row, value, editor) {{
                        editor.jqxDropDownList({{
                            source: dropdown{colname}{self.name},
                            displayMember: 'value',
                            valueMember: 'value',
                            autoDropDownHeight: true
                        }});
                    }}"""

            if columntype == "datetimeinput":
                extra += f""",
                    createeditor: function (row, value, editor) {{
                        editor.jqxDateTimeInput({{
                            formatString: '{format_val}'
                        }});
                    }}"""

            data_fields.append(f"{{ name : '{col}', type: '{type_str}'}}")
            total_width += width
            if col not in (self.treegrid_key, self.treegrid_parent):
                columns.append(
                    f"{{text: '{pretty}', datafield: '{col}', "
                    f"width: {width}"
                    f",cellclassname: render{number}{self.name}{extra} }}"
                )
            first_column = False

        # Build the JavaScript
        data_string = json.dumps(data, indent=4).replace("<", r"\u003c")
        data_field_string = multiline_comma_join(data_fields, 24)
        columns_string = multiline_comma_join(columns, 24)
        sortable = "true" if self.sortable else "false"

        if show_aggregates:
            aggregates = """true,
                showstatusbar: true,
                statusbarheight: 28"""
        else:
            aggregates = "false"

        # Grid dimensions
        if self.grid_width:
            width_js = f'"{self.grid_width}"'
            autowidth = "false"
        else:
            width_js = "null"
            autowidth = "true"
        if self.grid_height:
            height_js = f'"{self.grid_height}"'
            autoheight = "false"
        else:
            height_js = "null"
            autoheight = "true"

        selection_mode = (
            SELECTION_MODES.SINGLE_CELL
            if self.editable
            else self.selection_mode
        )

        # Build extra settings
        extra_settings_list = [
            f"width: {width_js}",
            f"height: {height_js}",
            f"sortable: {sortable}",
            f"columnsReorder: {str(self.reorderable).lower()}",
        ]
        if self.page_size:
            page_size_str = "pageSize" if self.is_treegrid else "pagesize"
            extra_settings_list.extend(
                ["pageable: true", f"{page_size_str}: {self.page_size}"]
            )
            if self.is_treegrid:
                extra_settings_list.append("pagerMode: `advanced`")
            if self.page_size_options:
                pso_str = str([str(x) for x in self.page_size_options])
                pso_name = (
                    "pageSizeOptions" if self.is_treegrid else "pagesizeoptions"
                )
                extra_settings_list.append(f"{pso_name}: {pso_str}")

        if not self.is_treegrid:
            if self.two_axis_scroll:
                # The built-in wheel handler prefers vertical scrolling.
                extra_settings_list.append("enablemousewheel: false")
            extra_settings_list.extend([
                "columnsresize: true",
                f"autoheight: {autoheight}",
                f"autowidth: {autowidth}",
                f"selectionmode: '{selection_mode}'",
                f"showheader: {str(self.show_headers).lower()}",
                f"showaggregates: {aggregates}",
            ])

        if self.column_header_height:
            extra_settings_list.append(
                f'columnsheight: "{self.column_header_height}"'
            )
        if self.filterable:
            extra_settings_list.extend([
                "filterable: true",
                f"filterMode: '{self.treegrid_filter_mode}'"
                if self.is_treegrid
                else "showFilterRow: true",
            ])

        extra_settings_list.append(f"""columns: [
                    {columns_string}
                ]""")

        editable_render = ""
        if self.editable:
            extra_settings_list.extend([
                "editable: true",
                "editmode: 'click'",
            ])
            editable_render = f"""if ($('#grid{self.name}').jqxGrid(
                'getcolumnproperty', column, 'editable')) {{
                    return 'editablecell'
                }}"""

        space_comma = ",\n" + " " * 20
        extra_settings = space_comma.join(extra_settings_list) + ",\n"

        grid_spec = "jqxTreeGrid" if self.is_treegrid else "jqxGrid"
        dropdown_fields = dropdown_fields + "\n" if dropdown_fields else ""

        # Build render functions
        editor = self._editor_js() if self.save_endpoint else ""
        mark = ""
        if editor:
            mark = (
                f"const mark = edits{self.name}.cellClass(data, column);"
                "if (mark) return mark;"
            )

        render_string = ""
        for cond, effect in self.format_tuples:
            render_string += f"""if ({cond}) {{
                    return '{effect}';
                }}
                """

        number = f"""
        function renderNumber{self.name}(row, column, value, data) {{
            {mark}
            """
        for cond, effect in self.format_number_tuples:
            number += f"""if ({cond} && value < 0) {{
                    return 'red{effect}';
                }}
                """
            number += f"""if ({cond}) {{
                    return '{effect}';
                }}
                """
        for cond, effect in self.format_tuples + [("value < 0", "redcell")]:
            number += f"""if ({cond}) {{
                return '{effect}';
            }}
            """
        number += "\n        }\n        "

        # Sort column
        sortcolumn = ""
        if self.default_sort_column:
            sortcolumn = f""",sortcolumn: '{self.default_sort_column}',
            sortdirection: '{self.sort_direction}'"""

        # Hierarchy for tree grid
        hierarchy = (
            f"""hierarchy: {{
                    keyDataField: {{ name: '{self.treegrid_key}' }},
                    parentDataField: {{ name: '{self.treegrid_parent}' }}
                }},
                id: '{self.treegrid_key}',"""
            if self.is_treegrid
            else ""
        )
        dark = 'theme: "metrodark",' if self.is_treegrid else ""

        local_data = (
            f"edits{self.name}.view" if self.collaborative
            else f"window.data{self.name}"
        )
        grid_js = f"""
            // Data for grid: {self.name}
            // Use window scope for SSE streaming compatibility
            window.data{self.name} = {data_string};
            {verification_js}
            {editor}
            {dropdown_fields}
            var source{self.name} = {{
                localdata: {local_data},
                datafields: [
                    {data_field_string}
                ],
                {hierarchy}
                datatype: 'json'{sortcolumn}
            }};
            var dataAdapter{self.name} = new $.jqx.dataAdapter(source{self.name});

            // Render functions

            function render{self.name}(row, column, value, data) {{
                {mark}{render_string}{editable_render}
            }}
            {number}

            // Constructing grid

            $("#grid{self.name}").{grid_spec}(
            {{
                {dark}
                {extra_settings}
                source: dataAdapter{self.name},
            }});
        """
        if self.is_treegrid and self.treegrid_expand > 0:
            # Expand only on initial binding. Snapshots restore user choices.
            grid_js += f"""
            (() => {{
                const tree = (...args) => $("#grid{self.name}").jqxTreeGrid(...args);
                let rows = tree("getRows");
                for (let depth = 0; rows.length && depth < {int(self.treegrid_expand)}; depth++) {{
                    const children = [];
                    for (const row of rows) {{
                        if (!row.records?.length) continue;
                        tree("expandRow", row["{self.treegrid_key}"]);
                        children.push(...row.records);
                    }}
                    rows = children;
                }}
            }})();
            """
        if self.is_treegrid:
            grid_js += f"""
            $("#grid{self.name}").data("flapiSnapshot", (rows, key) => {{
                const tree = (...args) =>
                    $("#grid{self.name}").jqxTreeGrid(...args);
                const parent = "{self.treegrid_parent}";
                if (key !== "{self.treegrid_key}" || !Array.isArray(rows)) {{
                    throw Error("Invalid tree snapshot");
                }}
                const ids = new Map();
                const expanded = [];
                for (const row of rows) {{
                    const id = row[key];
                    const owner = row[parent];
                    if (!(typeof id === "string" || Number.isSafeInteger(id)) ||
                        id === "" || ids.has(String(id)) ||
                        (owner != null && owner !== "" &&
                         ids.get(String(owner)) !== owner)) {{
                        throw Error("Expected unique keys and parents first");
                    }}
                    ids.set(String(id), id);
                    if (tree("getRow", id)?.expanded) expanded.push(id);
                }}
                const selected = tree("getSelection").map(row => row[key]);
                tree("clearSelection");
                window.data{self.name} = rows;
                source{self.name}.localdata = rows;
                tree({{source: new $.jqx.dataAdapter(source{self.name})}});
                for (const id of expanded) tree("expandRow", id);
                for (const id of selected) {{
                    if (ids.get(String(id)) === id) tree("selectRow", id);
                }}
            }});
            """
        if editor:
            grid_js += f"edits{self.name}.bind();"
        if self.two_axis_scroll:
            grid_js += self._wheel_js()
        if self.save_settings:
            grid_js += self._settings_js()
        if self.downloads:
            grid_js += self.downloads.javascript(self)
        return grid_js + self._click_hook_js()

    def _settings_js(self) -> str:
        try:
            owner = get_request_context().authenticated_user
        except NoContextError:
            owner = None
        options = {
            "owner": owner,
            "name": self.name,
            "key": self.settings_key,
            "enabled": self.save_settings,
            "columns": [
                str(col) for col in self.frame.columns
                if col != self.treegrid_level_col
            ],
        }
        settings = json.dumps(options).replace("<", r"\u003c")
        return f"\n;({_GRID_SETTINGS_JS})({settings});"

    def _wheel_js(self) -> str:
        """Scroll this grid on both axes with a wheel or trackpad."""
        return f"""
            (() => {{
                const grid = $("#grid{self.name}");
                grid[0].addEventListener("wheel", event => {{
                    if (event.ctrlKey || event.metaKey ||
                        event.defaultPrevented) return;
                    const mode = event.deltaMode;
                    let {{deltaX: dx, deltaY: dy}} = event;
                    if (event.shiftKey && !dx) [dx, dy] = [dy, 0];
                    if (mode === 1) {{
                        dx *= 16;
                        dy *= 16;
                    }} else if (mode === 2) {{
                        dx *= grid[0].clientWidth;
                        dy *= grid[0].clientHeight;
                    }}
                    const {{top, left}} = grid.jqxGrid("scrollposition");
                    grid.jqxGrid("scrolloffset", top + dy, left + dx);
                    const after = grid.jqxGrid("scrollposition");
                    if (after.top !== top || after.left !== left) {{
                        event.preventDefault();
                    }}
                }}, {{passive: false}});
            }})();
        """

    def _click_hook_js(self) -> str:
        """Generate JS for click hook handlers (empty if no hooks).

        Emits the per-grid config into window.FLAPI_GRID_HOOKS, then an
        IIFE that registers cellclick / celldoubleclick handlers. The
        IIFE's closure scopes pendingClick per-grid.
        """
        if self.row_hook is None and not self.column_hooks:
            return ""

        hooks_dict: dict[str, Any] = {}
        if self.row_hook is not None:
            hooks_dict["row"] = asdict(self.row_hook)
        if self.column_hooks:
            # Each column maps to a LIST of hooks (one per click type).
            hooks_dict["columns"] = {
                col: [asdict(h) for h in hooks]
                for col, hooks in self.column_hooks.items()
            }

        # Build the JS as a literal (no f-string) and substitute the two
        # unique tokens at the end — avoids brace-escaping hell.
        template = _CLICK_HOOK_JS_TEMPLATE
        return (
            template
            .replace("__FLAPI_GRID_NAME__", json.dumps(self.name))
            .replace("__FLAPI_GRID_ID__", self.name)
            .replace("__FLAPI_HOOKS_JSON__", json.dumps(hooks_dict))
        )

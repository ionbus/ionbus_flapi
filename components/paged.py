"""Read-only grids that keep just one server page in the browser."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from html import escape
from pathlib import Path
from typing import Any

import pandas as pd

from ionbus_flapi.components.dataframe import FrameComponent

_CLIENT = (Path(__file__).parents[1] / "grid_paged.js").read_text(
    encoding="utf8"
)


class PagedFrameComponent(FrameComponent):
    """Supply a typed schema and a page endpoint returning rows and total."""

    server_paged = True

    def __init__(
        self,
        frame: pd.DataFrame,
        *,
        name: str,
        endpoint: str,
        filters: Mapping[str, Iterable[str]] | None = None,
        exports: Mapping[str, str] | None = None,
        page_size: int = 25,
        format_dict: dict[str, dict[str, Any]] | None = None,
        **grid_options: Any,
    ) -> None:
        allowed = {
            "grid_height",
            "grid_width",
            "selection_mode",
            "show_headers",
            "column_header_height",
            "reorderable",
            "two_axis_scroll",
            "row_hook",
            "column_hooks",
            "format_tuples",
            "format_number_tuples",
        }
        unsupported = set(grid_options) - allowed
        if unsupported:
            raise ValueError(
                f"Unsupported server grid options: {sorted(unsupported)}"
            )
        if not name or not endpoint or not len(frame.columns):
            raise ValueError("Provide a grid name, endpoint and columns")
        if type(page_size) is not int or page_size < 1:
            raise ValueError("Expected a positive page size")
        self.filters = {k: tuple(v) for k, v in (filters or {}).items()}
        self.exports = exports or {}
        self.endpoint = endpoint
        self.limit = page_size
        if set(self.filters) & {"sort", "direction", "limit", "offset"}:
            raise ValueError("Reserved filter name")
        super().__init__(
            frame.iloc[:0].copy(),
            name=name,
            sortable=False,
            filterable=False,
            format_dict=format_dict or {},
            **grid_options,
        )

    def get_html(self) -> str:
        def select(label, field, values):
            options = "".join(
                f'<option value="{escape(str(value))}">{escape(str(value)) if value != "" else "All"}</option>'
                for value in values
            )
            return (
                f'<label>{escape(label)} <select name="{escape(field)}">'
                f"{options}</select></label> "
            )

        fields = "".join(
            select(k, k, ["", *v]) for k, v in self.filters.items()
        )
        fields += select("Sort by", "sort", self.frame.columns)
        fields += select("Direction", "direction", ["asc", "desc"])
        links = " ".join(
            f'<a download data-export="{escape(path)}">{escape(label)}</a>'
            for label, path in self.exports.items()
        )
        return f"""
        <div id="pager{self.name}">
          {fields}
          <button type="button" disabled>Previous</button>
          <button type="button" disabled>Next</button>
          <output aria-live="polite"></output>
          <button type="button" hidden>Retry</button>
          <p>{links}</p>
        </div>{super().get_html()}"""

    def get_document_ready_js(self) -> str:
        args = json.dumps([self.name, self.endpoint, self.limit]).replace(
            "<", r"\u003c"
        )
        return super().get_document_ready_js() + f"({_CLIENT})(...{args});"

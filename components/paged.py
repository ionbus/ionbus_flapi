"""Read-only grids that keep just one server page in the browser."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

from ionbus_flapi.components.dataframe import FrameComponent

_CLIENT = (Path(__file__).parents[1] / "grid_paged.js").read_text(
    encoding="utf8"
)


class PagedFrameComponent(FrameComponent):
    """Supply a typed schema and a page endpoint returning rows and total."""

    def __init__(
        self,
        frame,
        *,
        name,
        endpoint,
        filters=None,
        exports=None,
        page_size=25,
        format_dict=None,
    ):
        if not name or not endpoint or not len(frame.columns):
            raise ValueError("Provide a grid name, endpoint and columns")
        if type(page_size) is not int or page_size < 1:
            raise ValueError("Expected a positive page size")
        self.filters = filters or {}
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
        )

    def get_html(self):
        def select(label, field, values):
            options = "".join(
                f'<option value="{escape(str(value))}">{escape(str(value))}</option>'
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

    def get_document_ready_js(self):
        args = json.dumps([self.name, self.endpoint, self.limit]).replace(
            "<", r"\u003c"
        )
        return super().get_document_ready_js() + f"({_CLIENT})(...{args});"

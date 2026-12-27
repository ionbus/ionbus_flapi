"""Build opt-in, local export controls for client-side jqxGrid tables."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

FORMATS = ("csv", "xlsx")
SCOPES = ("current", "filtered", "all")


def _choices(values, allowed):
    if isinstance(values, str):
        values = [values]
    if not values or any(v not in allowed for v in values):
        raise ValueError(f"Select one or more of {allowed}")
    return list(dict.fromkeys(values))


class GridDownloads:
    def __init__(self, frame, formats, scopes):
        if not frame.columns.is_unique:
            raise ValueError("Downloads require unique column names")
        self.formats = _choices(formats, FORMATS)
        self.scopes = _choices(scopes, SCOPES)
        self.dates = {}
        for name, series in frame.items():
            if pd.api.types.is_datetime64_any_dtype(series.dtype):
                self.dates[name] = "datetime"
            elif series.dtype == object:
                kind = pd.api.types.infer_dtype(series, skipna=True)
                if kind in ("date", "datetime"):
                    self.dates[name] = kind

    def javascript(self, grid):
        columns = [
            str(col)
            for col in grid.frame.columns
            if col != grid.treegrid_level_col
            and grid.format_dict.get(col, {}).get("exportable", True)
        ]
        if not columns:
            raise ValueError("No exportable columns")
        options = {
            "name": grid.name,
            "columns": columns,
            "dates": self.dates,
            "formats": self.formats,
            "scopes": self.scopes,
        }
        source = Path(__file__).parents[1]
        script = (source / "grid_download.js").read_text(encoding="utf-8")
        excel = (
            (source / "grid_xlsx.js").read_text(encoding="utf-8")
            if "xlsx" in self.formats
            else "null"
        )
        settings = json.dumps(options).replace("<", r"\u003c")
        return f"\n;({script})({settings}, {excel});"

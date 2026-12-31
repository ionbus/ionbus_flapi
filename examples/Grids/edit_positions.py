"""Single-user demo. Saved quantities live until this process exits."""

from __future__ import annotations

from threading import Lock

import pandas as pd

from ionbus_flapi import (
    FlapiPage,
    FrameComponent,
    HtmlComponent,
    get_request_context,
    prepare_route,
    require_json_post,
)

MODES = {
    "changed_rows": "Changed rows",
    "immediate": "Immediate",
    "all_rows": "All rows",
}
QUANTITIES = {"AAPL": 40, "MSFT": 25, "GOOGL": 60, "IBM": 15, "AMZN": 50}
LOCK = Lock()


def edit_positions() -> FlapiPage:
    mode = get_request_context().args.get("mode", "changed_rows")
    if mode not in MODES:
        mode = "changed_rows"
    links = " &middot; ".join(
        f"<strong>{label}</strong>"
        if name == mode
        else f'<a href="?mode={name}">{label}</a>'
        for name, label in MODES.items()
    )
    with LOCK:
        positions = pd.DataFrame(
            QUANTITIES.items(), columns=["Symbol", "Quantity"]
        )
    grid = FrameComponent(
        frame=positions,
        name="Positions",
        editable=True,
        downloads=True,
        update_id="Symbol",
        save_endpoint=prepare_route("Grids", "save_positions"),
        save_mode=mode,
        sortable=True,
        filterable=True,
        format_dict={
            "Symbol": {"width": 150},
            "Quantity": {"width": 160},
        },
    )
    if mode == "immediate":
        instructions = (
            "Change a quantity and press Enter to save that cell. "
            "Try −1 to see the previous value restored."
        )
    else:
        instructions = (
            "Edit two quantities, including a negative one. Click Save. "
            "Correct the red cell and save again, or cancel both edits."
        )
    return FlapiPage(
        title="Edit positions",
        intro_markdown="""
            Change a quantity and compare saving a batch with sending each edit
            immediately. Try cancelling an unsaved change.
        """,
        objects=[
            HtmlComponent(f"<nav>{links}</nav><p>{instructions}</p>"),
            grid,
            HtmlComponent(
                "<p>Sort or filter by symbol before saving. Changed rows "
                "sends edited positions only. All rows includes filtered-out "
                "positions too. Both modes save only the edited fields.</p>"
                "<p>This single-user demo shares the same in-memory data "
                "across modes and browsers. Restart to reset it.</p>"
            ),
        ],
    )


@require_json_post
def save_positions() -> dict:
    """Validate the complete batch before committing any quantities."""
    data = get_request_context().json
    if not isinstance(data, dict):
        return {"ok": False, "message": "Expected a JSON object."}
    mode = data.get("mode")
    changes = data.get("changes")
    if (
        not isinstance(mode, str)
        or mode not in MODES
        or data.get("key") != "Symbol"
        or not isinstance(changes, list)
        or not changes
        or (mode == "immediate" and len(changes) != 1)
    ):
        return {"ok": False, "message": "Invalid edit request."}

    # Never trust a client-supplied row or apply untouched fields.
    pending = {}
    errors = []
    with LOCK:
        for change in changes:
            if not isinstance(change, dict):
                return {"ok": False, "message": "Invalid edit."}
            symbol = change.get("id")
            if (
                not isinstance(symbol, str)
                or symbol not in QUANTITIES
                or symbol in pending
                or change.get("field") != "Quantity"
            ):
                return {
                    "ok": False,
                    "message": "Unknown or duplicate position.",
                }
            quantity = change.get("new")
            message = ""
            if type(quantity) is not int or not 0 <= quantity <= 1_000_000:
                message = "Enter a whole number from 0 to 1,000,000."
            elif (
                type(change.get("old")) is not int
                or change["old"] != QUANTITIES[symbol]
            ):
                message = "The saved quantity has changed. Reload the page."
            if message:
                errors.append(
                    {
                        "id": symbol,
                        "field": "Quantity",
                        "message": f"{symbol} — {message}",
                    }
                )
            pending[symbol] = quantity
        if errors:
            return {"ok": False, "errors": errors}
        QUANTITIES.update(pending)
    message = "Saved."
    if mode != "immediate":
        rows = data.get("rows")
        if isinstance(rows, list):
            edits = "edit" if len(changes) == 1 else "edits"
            noun = "row" if len(rows) == 1 else "rows"
            message = f"Saved {len(changes)} {edits} from {len(rows)} submitted {noun}."
    return {"ok": True, "message": message}

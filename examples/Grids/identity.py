"""Demonstrate verified identity and application-owned access rules."""

from __future__ import annotations

from html import escape

import pandas as pd

from ionbus_flapi import (
    FlapiPage,
    FrameComponent,
    HtmlComponent,
    get_request_context,
    register_endpoint,
)


def who_am_i() -> FlapiPage:
    request = get_request_context()
    name = escape(request.authenticated_user or "Anonymous")
    return FlapiPage(
        title="Who am I?",
        objects=[
            HtmlComponent(
                f"<p>Verified user <strong>{name}</strong></p>"
                f"<p>External URL <code>{escape(request.base_url)}</code></p>"
                "<p>Open PersonalGrid and PersonalSettings in the same session. "
                "Compare the results with a second browser profile.</p>"
            )
        ],
    )


def personal_grid() -> FlapiPage:
    user = get_request_context().authenticated_user
    # Only send rows the current actor may read. Unknown users see no positions.
    grants = {
        "bob": [("AAPL", 100), ("MSFT", 25)],
        "george": [("IBM", 15), ("AMZN", 50)],
    }
    frame = pd.DataFrame(grants.get(user, []), columns=["Symbol", "Quantity"])
    return FlapiPage(
        title="Personal positions",
        objects=[
            HtmlComponent(
                f"<p>Positions available to {escape(user or 'Anonymous')}</p>"
            ),
            (
                FrameComponent(frame, name="MyPositions")
                if len(frame)
                else HtmlComponent("<p>No positions assigned.</p>")
            ),
        ],
    )


def personal_settings() -> FlapiPage:
    user = get_request_context().authenticated_user
    return FlapiPage(
        title="Personal settings",
        objects=[
            HtmlComponent(
                f"<p>Signed in as {escape(user or 'Anonymous')}. Filter the shared "
                "watchlist, then reload. The same browser can remember a different "
                "view for each account. Use Reset Settings before leaving a shared "
                "computer.</p>"
            ),
            FrameComponent(
                pd.DataFrame(
                    {
                        "Symbol": ["AAPL", "IBM", "MSFT", "AMZN"],
                        "Price": [185, 212, 415, 178],
                    }
                ),
                name="Watchlist",
                save_settings=True,
                sortable=True,
                filterable=True,
                settings_key="demo-watchlist",
                format_dict={
                    "Symbol": {"width": 200},
                    "Price": {"width": 160},
                },
            ),
        ],
    )


def register() -> None:
    for name, handler, description in [
        ("WhoAmI", who_am_i, "Check the verified user and HTTPS URL."),
        (
            "PersonalGrid",
            personal_grid,
            "View positions authorized for this account.",
        ),
        (
            "PersonalSettings",
            personal_settings,
            "Save a watchlist layout per account.",
        ),
    ]:
        register_endpoint("Grids", name, handler, ep_description=description)

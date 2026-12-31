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
        intro_markdown="""
            Check which user and external URL Flapi received through your
            reverse proxy.
        """,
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
        intro_markdown="""
            The server uses the verified login to select rows before sending
            them to the browser. Sign in as another user to compare the results.
        """,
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
        title="Remember a different grid layout for each user",
        intro_markdown="""
            Everyone receives the same watchlist. This browser remembers each
            verified user's filters, sort order and column widths in `localStorage`.

            1. Filter **Sector** to Technology, sort by **Price** and resize a column.
               Reload to see your saved view.
            2. Switch accounts on the same site in this browser. Change the filter,
               then switch back to recover your first view.
            3. Click **Reset Settings** to clear the current view.

            Without a verified login, everyone using this browser profile shares
            one anonymous view. Reset it before leaving a shared computer.
        """,
        objects=[
            HtmlComponent(
                f"<p>Current user <b>{escape(user or 'Anonymous')}</b></p>"
            ),
            FrameComponent(
                pd.DataFrame(
                    {
                        "Symbol": ["AAPL", "IBM", "MSFT", "AMZN"],
                        "Sector": [
                            "Technology",
                            "Technology",
                            "Technology",
                            "Consumer",
                        ],
                        "Price": [185, 212, 415, 178],
                    }
                ),
                name="Watchlist",
                save_settings=True,
                sortable=True,
                filterable=True,
                settings_key="demo-watchlist",
                format_dict={
                    "Symbol": {"width": 160},
                    "Sector": {"width": 180},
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
            "Save grid filters, sorting and column widths per account.",
        ),
    ]:
        register_endpoint("Grids", name, handler, ep_description=description)

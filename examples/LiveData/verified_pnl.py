"""A complete server table, small updates and periodic full-table checks."""

from __future__ import annotations

from threading import Lock

import pandas as pd

from ionbus_flapi import (
    EventStreamManager,
    FlapiPage,
    FrameComponent,
    FrameVerification,
    HtmlComponent,
    frame_checksum,
    frame_records,
)

# Demonstrate a mismatch in this tab only. The next delta replaces AAPL,
# leaving the two offsetting errors intact until the next checkpoint.
_TRY_IT = """
<p>Each tick updates AAPL. Watch the verified revision above the table.
Sort or filter the rows, then pause and resume to replay the checks.</p>
<p>
<button type="button" id="simulateMismatch" onclick="
    const rows = window.dataPositions;
    rows.find(row => row.Symbol === 'MSFT').Cents += 100;
    rows.find(row => row.Symbol === 'IBM').Cents -= 100;
    $('#gridPositions').jqxGrid('updatebounddata', 'cells');
    this.disabled = true;
">Simulate a $1 error in two positions</button>
</p>
<p>This adds 100 cents to MSFT and subtracts 100 from IBM in this tab.
The total stays the same. The next whole-table check freezes the display.
Choose <b>Reload</b> to get a fresh snapshot from the server.</p>
"""


class VerifiedPnL:
    def __init__(self, manager: EventStreamManager):
        self.manager = manager
        self.lock = Lock()
        self.revision = 0
        self.positions = pd.DataFrame(
            {"Symbol": ["AAPL", "MSFT", "IBM"], "Cents": [0, 1250, -450]}
        )
        self.checks = FrameVerification(every_seconds=5, every_updates=8)

    def publish(self, aapl_price: float) -> None:
        """Only AAPL changes. A checkpoint always covers all three symbols."""
        with self.lock:
            self.positions.at[0, "Cents"] = round((aapl_price - 175.50) * 100)
            self.revision += 1
            update = {
                "MessageType": "grid",
                "GridName": "Positions",
                "UpdateId": "Symbol",
                "Revision": self.revision,
                "Rows": frame_records(self.positions.iloc[:1]),
            }
            if self.checks.due():
                update.update(frame_checksum(self.positions, key="Symbol"))
            self.manager.broadcast_event("verified_pnl", update)

    def page(self) -> str:
        # Flapi subscribes during rendering. Hold the publisher lock through
        # str(page) so no delta can slip between snapshot and subscription.
        with self.lock:
            grid = FrameComponent(
                self.positions,
                name="Positions",
                verify_key="Symbol",
                revision=self.revision,
                sortable=True,
                filterable=True,
                format_dict={
                    "Symbol": {"width": 150},
                    "Cents": {"name": "P&L (cents)", "width": 180},
                },
            )
            page = FlapiPage(
                title="Verified P&amp;L — simulated positions",
                intro_markdown="""
                    The browser compares a checksum of the full grid with the
                    server’s expected state. Try the simulated bad update to see
                    how a mismatch is reported.
                """,
                objects=[grid, HtmlComponent(_TRY_IT)],
                stream=(self.manager, "verified_pnl"),
            )
            return str(page)

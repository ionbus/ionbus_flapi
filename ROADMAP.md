# Flapi roadmap and design review

**Draft for review · December 27, 2026 · Baseline `5cfe473`**

The goal is to make common applications easy to build from working examples
and to make live data trustworthy enough for a P&L display. This is a
planning document. Proposed APIs, priorities and effort estimates are open
for discussion.

## Suggested order

1. **Start with one complete tutorial.** Use the existing live tree to
   establish a format that works both in the browser and in the installed
   Python package. Then add a form that drives multiple views.
2. **Prototype state verification on a small P&L table.** Agree on the
   failure behavior and demonstrate a missed update before generalizing
   the API to tree grids.
3. **Build an editable positions workflow.** Use it to decide what belongs
   in Flapi for saving edits, exporting data and remembering grid settings.
4. **Combine the live examples into a dashboard.** Use it to test pause,
   verification and connection status together. Tackle background jobs
   and server-side pagination separately.

For review, refer to the IDs below. Mark a proposal accepted, deferred or
complete in the same file. When completing one, link its example and tests.
Effort is relative. Small means mostly example code, medium means a focused
framework change, and large means coordinated server and browser work.

## Already working

| Capability | Where to try it | Current boundary |
|---|---|---|
| Live line chart and candlesticks | [Live plots](examples/README.md#live-plots) | Four ticks make one candle. `MaxPoints` limits retained history. |
| Live positions tree | [Live tree grid](examples/README.md#live-tree-grid) | Existing cells and parent totals update by key. The hierarchy stays fixed. |
| Pause and ordered replay | [Stream client](event_stream.py) and [replay tests](tests/test_pause.py) | The tab buffers received messages, including during catch-up. A reload clears the queue. A network outage can leave a gap. |
| Task-based example index | [Bundled guide](examples/README.md) | Generated demos include the guide. Most entries still need a walkthrough. |

The [live example tests](tests/test_live_examples.py) cover price bars and
account totals. Use the existing simulated feed for repeatable demonstrations.
Keep examples in this package so users and coding assistants can inspect
them without cloning the development server.

## Runnable examples and documentation

| ID | Proposal | Effort | What the reader should be able to do |
|---|---|---|---|
| D1 | Turn each example into a tutorial | Small per page | Find a task, run it, inspect the relevant Python and adapt one setting. Start with the two live pages, then frozen panes, click hooks and dependent form choices. |
| E1 | One form controlling several views | Small | Select account and date range once. Update a positions grid, a summary grid and a chart from the same filtered data. Show a useful empty result. |
| E2 | Editable grid with Save and Cancel | Small–medium | Edit quantities, cancel back to the last saved values, then save valid changes. Reject an invalid quantity without losing other edits. Use row IDs after sorting. |
| E3 | Live dashboard | Medium | Combine a positions tree, P&L totals and a rolling chart. Pause once, resume, and confirm the components agree at the same update number. |
| E4 | Detect a missed P&L update | Medium after V1 | Deliberately skip a delta or alter one value in a simulated feed. Show why a connected page can still be wrong and how reload restores a verified snapshot. |

**D1 tutorial format.** Each page should answer five questions.

- What problem does this solve, and what should I see?
- What should I click or change, and how do I know it worked?
- Which Python creates the component, registers the route and supplies data?
- What is the smallest working snippet, and which names must match?
- What can I change, and what are the important limitations?

Use a short explanation on the page and a link to the corresponding
function in the [example guide](examples/README.md). Keep the working
source authoritative. If adding a “Show Python” control, limit it to
bundled examples. Check links and snippets in a generated project with a
custom URL prefix. Describe optional dependencies and sample data.

**Start E1 and E2 with existing components.** See [Forms](examples/Forms/endpoints.py),
[Grids](examples/Grids/endpoints.py) and [Layout](examples/Layout/endpoints.py).
Try `FormComponent`, `FrameComponent(editable=True)`, `ColumnsContainer`
and `PlotlyComponent` before adding public options. Verify how edits reach
the server, including filtered rows, and document whether Save submits
changed rows or the whole table.

## Proposed framework features

| ID | Feature and companion example | Effort | First useful result |
|---|---|---|---|
| V1 | Opt-in state verification for live tables | Large | A P&L page detects missing or incorrect data and warns the user to reload. See the design below. |
| F1 | DataFrame downloads | Small–medium | Export positions as CSV, then Excel. Clearly label whether export includes the current view or all matching rows. Test filtering, column order, dates and text that spreadsheet software might treat as formulas. |
| F2 | Remember grid settings | Medium | Reload a grid with its sort, filters, column order and widths intact. Provide Reset. Scope preferences by user, page and grid, and handle renamed columns. |
| F3 | Background jobs with progress | Medium | Start a slow report, display progress, report failure or completion and download the result. Keep each user's results private. Decide how cancellation and reconnects work. |
| F4 | Server-side pagination | Large | Load only the requested page of a large positions table. Apply filters and stable sorting on the server. Show total matches and ignore stale responses after rapid changes. |
| F5 | Dynamic tree updates | Medium–large | Add, remove or move a position by key. Recompute affected totals and retain expansion and selection for surviving rows. Define behavior when the selected row disappears. |

For F1 and F4, agree on one definition of “all matching rows” so exports
and page totals agree. For F3, reuse the existing event stream for progress
and keep job execution independent of an open browser connection.

## V1 design review — live table state verification

**User requirement.** Verification is optional. A P&L page must be able to
tell the user when the displayed data disagrees with the server and direct
them to reload. Start with a complete, keyed table in the browser.

**Proposed behavior.** Keep connection health, pause status and data
correctness separate. A heartbeat can indicate the connection is alive
while a position is missing. A checksum can match an old snapshot while
the feed is stale.

| Signal | What it establishes | Proposed response |
|---|---|---|
| Snapshot and sequence | Which revision the client started from and whether it applied consecutive changes | Detect gaps and a changed stream generation. Never silently continue across either. |
| Periodic checkpoint | Whether the client and server agree at a specific revision | Compare row count and checksum. Record the last successful revision and time. |
| Heartbeat | Whether the feed has been heard from recently, even if no values moved | Display a stale or disconnected indicator after a configurable timeout. |
| Pause and replay | Whether the displayed values are intentionally behind | Show the queued count and the last verified revision. Check each checkpoint when replay reaches it. |

### Proposed message flow

1. Subscribe and obtain a complete snapshot with a stream generation and
   sequence number. Buffer concurrent deltas during snapshot creation so
   the initial page load cannot lose the first update.
2. Give each logical table its own sequence within its subscription.
   Increment it once per batch of inserts, changes or deletes. Other
   subscribers' events and heartbeats must not create apparent gaps.
3. The publisher periodically computes a checkpoint from its authoritative
   dataset at exactly the advertised revision. A sender that only has
   deltas needs a snapshot provider or a maintained copy of that dataset.
4. Queue checkpoints and updates in the same order. Compare against the
   browser's applied row data at that revision, including hidden, filtered
   and collapsed rows. Heartbeats may still update connection status during
   a pause.
5. On a confirmed mismatch, keep a prominent warning visible. Proposed
   default for P&L pages is to freeze further data changes until a reload
   obtains a fresh verified snapshot. Show the last verified time and a
   **Reload page** button.

> **Data out of sync.** The displayed positions may be incomplete or
> incorrect. Reload this page before relying on these values.

Illustrative checkpoint for discussion. No message fields or API names
have been finalized.

```json
{
  "MessageType": "verify",
  "GridName": "Positions",
  "Generation": "session-7",
  "Sequence": 12345,
  "RowCount": 247,
  "Checksum": "<digest of normalized rows at revision 12345>"
}
```

**What counts as equal?** Use unique, stable position IDs. Sort by those
IDs and use an agreed column order. Specify types, nulls, timestamps and
decimal precision on both sides. For example, integer cents avoid
comparing formatted currency strings. Define whether derived totals and
tree parent keys participate. The P&L demo should verify individual
positions even when two wrong values cancel out in the total.

**Scope.** Start with detection and an explicit reload. Automatic recovery
after network loss, durable event history and verification of partial
server-paged datasets are separate problems. A checksum over the browser's
data model cannot detect a rendering-only error.

### Acceptance tests for E4 and V1

- [ ] With verification disabled, existing publishers and pages need no changes.
- [ ] Sort, filter, scroll, collapse branches and reorder columns without a false alarm.
- [ ] Drop one update, delete a row or change two values while preserving the total. Detect each case.
- [ ] Pause at revision 100, queue 101–120 and a checkpoint at 110, then resume. Check 110 before applying 111. Repeat with 107 missing.
- [ ] Stop heartbeats and simulate a server restart. A stale page must never claim to be current.
- [ ] Reload after a mismatch. Clear the warning only after a successful fresh verification.

## Questions for Charles and Claude

1. Which examples would you build first? Can E1 and E2 stay entirely in
   example code, and what exact limitation would justify a framework change?
2. Should V1 configure verification on the stream publisher, the grid, or
   both? Who owns the authoritative snapshot for a filtered subscription?
3. Which canonical data representation should Python and JavaScript share?
   What checkpoint frequency is affordable for a realistic positions table?
4. Should a sequence gap freeze the page immediately, or request a fresh
   snapshot first? How should duplicate events and paused reconnects behave?
5. How should a long pause handle memory pressure without silently dropping
   events? Should a page that cannot retain its backlog require a reload?
6. Which features need browser tests in Safari and on Windows? Which should
   have the same behavior on Flask, FastAPI and Robyn before release?

For each recommendation, cite an ID, identify the smallest useful change
and give one test that would show it works. Record decisions here as the
review progresses.

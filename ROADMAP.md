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
3. **Ship single-user editing (F6a, E2a).** Support saving changed rows,
   immediate edits and full-frame submission without requiring a proxy.
4. **Run the local Caddy example (E5).** Sign in as Bob and George in
   separate browsers on one development machine. No home lab is required.
5. **Add collaborative editing (F6b, E2b).** Use those two sessions to
   demonstrate attribution, live notifications and conflict resolution.
6. **Combine the live examples into a dashboard.** Use it to test pause,
   verification and connection status together. Schedule exports, saved
   settings, dynamic trees, background jobs and pagination before F7.
7. **Leave reverse proxy and deployment support (F7) until last.**
   Use the home lab to validate deployment guidance once it is available.

For review, refer to the IDs below. Mark a proposal accepted, deferred or
complete in the same file. When completing one, link its example and tests.
Effort is relative. Small means mostly example code, medium means a focused
framework change, and large means coordinated server and browser work.

## Already working

| Capability | Where to try it | Current boundary |
|---|---|---|
| Live line chart and candlesticks | [Live plots](examples/README.md#live-plots) | Four ticks make one candle. `MaxPoints` limits retained history. |
| Live positions tree | [Live tree grid](examples/README.md#live-tree-grid) | Existing cells and parent totals update by key. Unknown keys are skipped. Inserts and deletes need F5. |
| Pause and ordered replay | [Stream server and browser client](event_stream.py) and [replay tests](tests/test_pause.py) | The tab buffers received messages, including during catch-up. A reload clears the queue. Slow clients can be dropped and reconnect silently without a snapshot. Replay errors are logged and skipped. |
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
| E2a | Single-user editing | Medium with F6a | Save and cancel edits, handle validation errors and compare all three save modes. |
| E2b | Collaborative editing | Medium with F6b | Use two signed-in sessions to see who changed a value and resolve conflicts. |
| E3 | Live dashboard | Medium | Combine a positions tree, P&L totals and a rolling chart. Pause once, resume, and confirm the components agree at the same update number. |
| E4 | Detect a missed P&L update | Medium after V1 | Deliberately skip a delta or alter one value in a simulated feed. Show why a connected page can still be wrong and how reload restores a verified snapshot. |
| E5 | Local Caddy example | Small | Use two accounts on one machine and confirm Flapi receives the correct username in each browser. |
| E6 | Start-of-day cache | Medium | Watch a slow initial load and restart from a local cache. |
| E7 | Follow a report across pages | Medium with F3 | Submit once and use the same job ID on the progress, detail and results pages, including after a reload. |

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

**Start E1 with existing components.** See [Forms](examples/Forms/endpoints.py),
[Grids](examples/Grids/endpoints.py) and [Layout](examples/Layout/endpoints.py).
Try `FormComponent`, `FrameComponent`, `ColumnsContainer` and
`PlotlyComponent` before adding public options.

## Proposed framework features

| ID | Feature and companion example | Effort | First useful result |
|---|---|---|---|
| V1 | Opt-in state verification for live tables | Large | A P&L page detects missing or incorrect data and warns the user to reload. See the design below. |
| F1 | DataFrame downloads | Small–medium | Export positions as CSV, then Excel. Clearly label whether export includes the current view or all matching rows. Test filtering, column order, dates and text that spreadsheet software might treat as formulas. |
| F2 | Remember grid settings | Medium | Reload a grid with its sort, filters, column order and widths intact. Provide Reset. Scope preferences by user, page and grid, and handle renamed columns. |
| F3 | Background jobs with progress | Medium | Start a slow report, display progress, report failure or completion and download the result. Recover status by job ID after reconnecting. Keep results private. |
| F4 | Server-side pagination | Large | Load only the requested page of a large positions table. Apply filters and stable sorting on the server. Show total matches and ignore stale responses after rapid changes. |
| F5 | Dynamic tree updates | Medium–large | Add, remove or move a position by key. Recompute affected totals and retain expansion and selection for surviving rows. Define behavior when the selected row disappears. |
| F6a | Single-user grid editing | Medium | Save edits through a Python endpoint, validate input and handle rejected changes. Ship with E2a. |
| F6b | Collaborative editing | Large | Attribute and broadcast committed changes, preserve drafts and resolve conflicts. Ship with E2b after E5. |
| F7 | Reverse proxy and deployment support | Large, last | Validate deployment recipes and identity configuration across backends. |

For F1 and F4, agree on one definition of “all matching rows” so exports
and page totals agree.

## F1 — CSV and Excel downloads

**Agreed default.** When downloads are enabled, let the user choose the
format and scope at download time. Allow the application to restrict the
available choices per grid. Skip a selector when only one choice remains.

| Scope | Rows | Columns |
|---|---|---|
| Current view | All rows matching the filters, in grid sort order | Visible columns in display order |
| Filtered data | All rows matching the filters, in grid sort order | All exportable columns, including hidden ones |
| All data | All rows available to the user before grid filters | All exportable columns, including hidden ones |

Preselect the current view when available. Show the row count and flag
scopes that include hidden columns. For paged grids, include matching rows
across pages. Offer only scopes the application can deliver completely.

Hiding a column is a display preference. Keep confidential data out of
the browser and enforce access rules on server-generated exports. A grid
can offer only the current view for a report or limit large exports to CSV.

Test with 10,000 rows filtered to 150, a hidden column and a custom sort.
Verify the three scopes, restricted choices and spreadsheet-safe text.

## Background work — two runnable examples

### E6 — shared start-of-day data

Start with the [LiveData initialization and shutdown pattern](examples/LiveData/endpoints.py).
The application owns the data and refresh logic. This example can ship
independently of the user job API.

1. On startup, check for a complete cache for the current business date.
   On a miss, run a simulated slow load in the background. Show loading
   status while the rest of the server remains usable.
2. Save the dated data and refresh metadata in a local `.pkl.gz` file in
   the server's writable cache directory. Read only the application's own
   trusted files. Write a temporary file and atomically replace the cache
   after a successful refresh.
3. On a same-day restart, serve the cache immediately. Show the data
   date and any load error. Demonstrate a cold start, a warm restart
   and a restart on the next business day.

**Deferred.** Revisit automatic five-minute refreshes and daily rollover
when `ionbus_utils` provides a callback scheduler. E7 can proceed independently.

### E7 and F3 — user-submitted report

1. Submit a report once. Return a job ID and redirect to a bookmarkable
   progress page. Carry that ID through details, results and download links.
   Opening any of those pages must never launch another calculation.
2. Maintain status, progress, messages and the result reference independently
   of the browser. Check ownership on every request and subscription.
3. Fetch current status by ID on page load and reconnect. Use polling as a
   baseline and optionally stream progress for faster feedback. A missed
   completion event must not leave the page waiting indefinitely.
4. Demonstrate closing the tab mid-run, following the same job from two
   pages and returning after completion. Show failure and expired-job states.
   Verify that another user cannot retrieve the result with the ID alone.

A single-process, in-memory example can demonstrate browser recovery.
Recovery after a server restart requires a separate design for durable
job state and execution. Leave cancellation and external workers open for
review.

## Identity and access — shared design for F2, F3 and F6b

**Agreed boundary.** An upstream service authenticates the user. Flapi
reads the identity supplied by a trusted proxy and exposes it consistently
to application code. The application decides what that user may see or
change. Login, logout, passwords, MFA and SSO stay upstream. Keep the identity
interface independent of the proxy. Use Caddy for the local tutorial and
support both Caddy and Nginx for deployment through the same header mapping.

**Existing support.** [Request handling](request.py) recognizes
`X-Webauth-User` and `Remote-User` (normalized to `remote_user`).
[Proxy handling](proxy.py) and [proxy tests](tests/test_proxy.py) are the
starting point. The Windows account fallback in `usually_get_username()`
identifies a local account and must never establish a remote visitor's identity.

**Proposed configuration.** Allow deployments to select an identity header
and require an identified user. Consider optional mappings for email, display
name and groups. Use a stable user identifier for ownership and attribution.
The application decides how groups affect permissions. Document how the
proxy strips client-supplied identity headers and their aliases, sets trusted
values and prevents direct access to the backend.

| Feature | Behavior when the request has no verified identity |
|---|---|
| F2 preferences | Keep anonymous settings local to the browser, separate from named users' settings. |
| F3 jobs | Require an identified owner for private jobs unless the application supplies isolated anonymous sessions. Check ownership for status, downloads and cancellation. |
| F6b collaborative edits | Require an identified actor for attributed changes. Never use a name from the edit payload. |

## E2a and F6a — single-user editing

Flapi supplies the editing controls, request and response formats, and
validation feedback. The application authorizes, validates and saves edits.
Ship this milestone independently of multi-user identity and live updates.

[FrameComponent](components/dataframe.py) already supports editing cells in
flat grids. The save protocol below is proposed. Prioritize changed rows and
immediate saves. Also support submitting the full frame.

| Proposed mode | Trigger | What the application receives |
|---|---|---|
| `changed_rows` | Save | Modified rows keyed by stable ID, with the changed fields identified |
| `immediate` | Finish editing a cell | One row ID, field and proposed change |
| `all_rows` | Save | The entire frame including filtered rows, with edits identified so untouched values cannot overwrite concurrent changes |

### Required single-user walkthroughs

For both editing milestones, include launch instructions, the Python
handler, sample requests and responses, and reproducible steps using the
same positions dataset.

- [ ] **Save and Cancel.** Sort and filter the grid, edit two quantities
  and submit only changed rows. Reject a negative quantity, highlight the
  error and preserve both drafts for correction. Demonstrate Cancel and
  show how switching to full-frame submission changes the payload.
- [ ] **Immediate editing.** Commit a cell when editing finishes. Reject
  an invalid edit, restore the last saved value and explain the rejection.

## E5 — local Caddy example

Bundle a minimal Caddyfile and instructions for creating two local test
accounts. Use HTTPS and forward the authenticated username through the
existing `X-Webauth-User` support. Strip client-supplied identity aliases
and keep the backend on loopback. Confirm that two browser sessions see
their respective identities and an unauthenticated request is refused.
Keep Caddy optional. This example needs no Proxmox, Tailscale or F7 work.

## E2b and F6b — collaborative editing

Build on F6a and E5. Flapi adds live notifications, conflict display and
a standard change record. The application identifies the user, decides
whether to accept a change and owns storage and history retention.

### Proposed save and notification flow

1. Keep unsaved edits separate from the latest committed rows. Remember
   the original value and revision when editing starts. V1 checks only
   committed data. Cancel reveals the latest committed value.
2. Submit the stable row ID, column, original revision and proposed value
   for each change. The application derives the actor from the authenticated
   request. A browser-supplied name is insufficient for attribution.
3. Check the revision and write atomically. The example uses per-cell
   revisions so independent fields can change concurrently. Applications
   can enforce stricter rules when fields depend on each other.
4. After a successful commit, publish a change record with actor, server
   timestamp, row ID, column, old and new values and revision. Use the same
   revision in the save response and live event so the sender applies it
   once regardless of arrival order.
5. On a conflict, show the original value, the latest committed value and
   its author, and the user's draft. Let the user accept the latest value
   or submit a new edit against the latest revision, subject to the same
   checks. Never silently replace a draft or overwrite another user's work.

### Required collaborative walkthroughs

- [ ] **Live notification.** In immediate mode, show the other viewer the
  accepted value and who changed it. Rejected edits must stay private.
- [ ] **Bob and George in two browser sessions.** Both start at AAPL
  quantity 100. George drafts 200. Bob saves 150. George sees Bob's change
  without losing his draft. Submit the stale edit and show the conflict.
  Retry against the new revision. The activity view should show Bob changing
  100 to 150 and George changing 150 to 200, each exactly once. Repeat with
  different columns and confirm both edits succeed. Verify V1 still passes
  while George has a draft.
- [ ] **Replace the demo store.** Start with a single-process in-memory
  example and clearly label simulated identities. Show a persistent variant
  using SQLite with a conditional write and history insert in one transaction.
  Demonstrate a denied edit and confirm it produces no committed change.
  Point out where to plug in the application's identity and permissions.

## Live stream reliability — shared by all live pages

Show connection health independently of optional table verification. Today
Flask and FastAPI can stay silent while idle. Robyn sends keep-alive comments
that page code cannot observe. Send an explicit heartbeat message on all
three backends. Show stale, disconnected and reconnected states even while
paused. A successful reconnect alone cannot establish that data is current.

| Interruption policy | Behavior |
|---|---|
| Freeze | Default for verified pages. Stop applying updates, preserve drafts and offer Reload. |
| Reload | Request a fresh page and snapshot automatically. As a proposed safeguard, freeze instead if edits are unsaved or a reload already failed. |
| Continue | Default for ordinary pages. Resume with a persistent warning that updates may be missing until a fresh snapshot restores confidence. |

Use these policies when delivery is uncertain. A confirmed sequence gap,
failed update during live processing or replay, or checksum mismatch means
the affected stream is out of sync. Stop applying data and require a fresh
snapshot even if Continue was selected. Reload may automate that step.
Discard duplicate messages within the same stream generation before applying
them, especially for plots that append points. A new generation requires
a new baseline.

Bound the browser pause queue with a configurable limit. If it fills,
stop consuming updates and require a reload. Never silently discard queued
events and resume as if replay succeeded.

### Acceptance tests

Run the stream, pause and verification scenarios on Safari for macOS and
a Windows browser against Flask, FastAPI and Robyn.

- [ ] Force a slow-client disconnect and automatic reconnect. Show the interruption, including while paused, and exercise each policy.
- [ ] Fail an update live and during replay. Show the error and stop before the next update.
- [ ] Duplicate a plot event and confirm one point is appended. Skip a sequence and confirm processing stops.
- [ ] Exceed the pause limit and require a reload. Below the limit, replay every received update in order.
- [ ] Confirm idle heartbeats reach page code and a timeout marks the feed stale.
- [ ] Confirm automatic reload cannot discard pending edits or cause a reload loop.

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

### Agreed verification design

The application owns the authoritative DataFrame. Flapi needs no second
server-side copy. The publisher sends changed rows and can attach a
checkpoint describing the **whole table after those changes**. The browser
automatically verifies any checkpoint it receives.

The API names below are illustrative. Keep the calculation independent of
scheduling so applications can choose their own policy.

```python
# Create once per published table and subscription.
verification = FrameVerification(every_seconds=10, every_updates=100)

# When verification is due, use the same revision as the outgoing update.
checkpoint = frame_checksum(positions[display_columns], key="PositionId")
```

- `frame_checksum()` returns a row count and frame-wide checksum. Include
  every row in the subscription and only the columns sent to the browser,
  including the stable key. Exclude server-only columns.
- With verification enabled, always include a checkpoint in the initial
  snapshot. After that, the optional helper triggers on **whichever comes
  first**, elapsed time or update count. Reset both after each checkpoint.
  Count update batches per table, regardless of the number of changed rows.
- Either threshold can be used alone. Set `every_updates=1` to verify every
  update. With the example settings, a batch every ten seconds is checked
  every time, one per second every ten batches, and 1,000 per second every
  100 batches. These settings are examples, not fixed defaults.
- Allow a publisher to send a standalone checkpoint for the current revision
  when the table is idle. The publisher decides when to send idle checks.

### Proposed message flow

1. Subscribe and obtain a complete snapshot with a stream generation,
   table revision and initial checkpoint. Buffer concurrent changes and
   apply only those newer than the snapshot.
2. Track delivery with a per-connection sequence. Separately, the publisher
   assigns a table revision to each batch of inserts, changes or deletes.
   Heartbeats and standalone checkpoints do not advance the table revision.
3. When due, attach the checkpoint to the update for that revision. The
   browser applies the batch first, then checks the complete underlying
   row data, including hidden and filtered rows. Skip the calculation for
   updates without a checkpoint.
4. During pause, queue updates and standalone checkpoints in arrival order.
   During replay, finish checking each revision before applying the next
   batch. Heartbeats may still update connection status during a pause.
5. On a confirmed mismatch, keep a prominent warning visible. Proposed
   default for P&L pages is to freeze further data changes until a reload
   obtains a fresh verified snapshot. Show the last verified time and a
   **Reload page** button.

> **Data out of sync.** The displayed positions may be incomplete or
> incorrect. Reload this page before relying on these values.

Illustrative standalone checkpoint. A verified grid update carries the same
`Revision`, `RowCount` and `Checksum` fields alongside its changed rows.
The wire format is still open for review.

```json
{
  "MessageType": "verify",
  "GridName": "Positions",
  "Generation": "session-7",
  "Sequence": 45678,
  "Revision": 12345,
  "RowCount": 247,
  "Checksum": "<digest of normalized rows at revision 12345>"
}
```

**What counts as equal?** Use unique, stable position IDs. Sort by those
IDs and use a canonical column order independent of display order.
Use integer cents for the P&L demo and ISO 8601 UTC timestamps.
Define nulls, column types and decimal precision in shared test fixtures.
Compare Python and JavaScript results before selecting a checksum algorithm.
Measure the cost on realistic tables before choosing default intervals. Define whether derived totals and
tree parent keys participate. The P&L demo should verify individual
positions even when two wrong values cancel out in the total.

**Scope.** Start with detection and a fresh page load. Incremental recovery
after network loss, durable event history and verification of partial
server-paged datasets are separate problems. A checksum over the browser's
data model cannot detect a rendering-only error.

### Acceptance tests for E4 and V1

- [ ] With verification disabled, existing publishers and pages need no changes.
- [ ] Verify the initial snapshot, then update one row and check the whole table. Changing a server-only column must have no effect.
- [ ] Test time alone, count alone and both together with a simulated clock. Confirm both thresholds reset after either fires.
- [ ] Verify an idle table with a standalone checkpoint without advancing its revision.
- [ ] Sort, filter, scroll and reorder columns without a false alarm.
- [ ] Drop one update, delete a row or change two values while preserving the total. Detect each case.
- [ ] Pause at revision 100, queue 101–120 and a checkpoint at 110, then resume. Check 110 before applying 111. Repeat with 107 missing.
- [ ] Stop heartbeats and simulate a server restart. A stale page must never claim to be current.
- [ ] Reload after a mismatch. Clear the warning only after a successful fresh verification.

## F7 — reverse proxy and deployment support (last)

Expand E5 into deployment guidance after the other milestones. Validate
the separate proxy and application hosts in the home lab when available.
Keep infrastructure provisioning outside Flapi.

- Bundle working `Caddyfile` and `nginx.conf` examples with the package.
  Run the same identity and streaming checks through both proxies.
- Document Caddy setup on macOS, Windows and Linux. Evaluate optional
  generation of proxy configuration with the example server.
- Test configurable identity headers, required users, missing or spoofed
  identities and private job ownership across Flask, FastAPI and Robyn.
- Verify live streaming, pause and replay through the proxy. Confirm
  clients cannot bypass the proxy by connecting directly to Flapi.
- Add a Tailscale Serve recipe, a systemd service example and
  optional deployment notes for separate Proxmox LXC containers.

## Questions for Charles and Claude

1. Should a batch save reject every edit if one fails, or allow partial
   success? How should E2a explain the result to the user?
2. How should the publisher communicate the key and column types to the
   browser?
3. Which canonical data representation should Python and JavaScript share?
   What checkpoint frequency is affordable for a realistic positions table?
4. What pause limit is appropriate for typical grids and high-rate plots?
   Measure browser memory use before choosing the default.

For each recommendation, cite an ID, identify the smallest useful change
and give one test that would show it works. Record decisions here as the
review progresses.

# Flapi design notes

[Roadmap and priorities](ROADMAP.md) · December 27, 2026

The baseline records the starting point. Check the roadmap for completion
status. API names and effort estimates for future work are provisional.
The IDs match the review and stay the same when priorities change.

## Baseline at `5cfe473`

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

## Tutorials and forms

**D1 · Small per tutorial.** Start with the live tree and live plots.
Then cover frozen panes, click hooks and dependent form choices.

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

**E1 · Small.** Select an account and date range once. Update a positions
grid, summary grid and plot from the same filtered data. Show a useful
empty result when no rows match.

**Start E1 with existing components.** See [Forms](examples/Forms/endpoints.py),
[Grids](examples/Grids/endpoints.py) and [Layout](examples/Layout/endpoints.py).
Try `FormComponent`, `FrameComponent`, `ColumnsContainer` and
`PlotlyComponent` before adding public options.

## Stream reliability

**Implemented.** [Server](event_stream.py) and [browser client](stream_client.js)
use SSE IDs and idle heartbeats on all three backends. A successful reconnect
alone cannot establish that data is current. The defaults are a 10-second
timeout and a queue limit of 10,000 messages per tab. See
[configuration and limits](REFERENCE.md#live-feed-reliability).

| Interruption policy | Behavior |
|---|---|
| Freeze | Recommended for critical pages. Stop applying updates, preserve drafts and offer Reload. |
| Reload | Request a fresh page and snapshot automatically. Block repeated attempts until 60 healthy seconds have elapsed. Preserve edits. |
| Continue | Default for ordinary pages. Clear transient warnings after proven continuity. Keep warnings about skipped updates until reload. |

Report disconnections immediately. Verified pages wait up to the configured
grace period for the same stream and a matching sequence. A new generation,
sequence gap or checksum mismatch requires a fresh snapshot. Skip failed
updates only on unverified Continue pages and display a persistent warning.

Bound the browser pause queue with a configurable limit. If it fills,
stop consuming updates and require a reload. Never silently discard queued
events and resume as if replay succeeded.

### Acceptance tests

[Server tests](tests/test_event_stream.py) and [Node client tests](tests/test_pause.py)
cover the following cases. A macOS WebKit smoke test also checked idle
heartbeats, pause, replay and a forced subscription replacement with
Flask, FastAPI and Robyn.

- [x] Force a slow-client disconnect and automatic reconnect. Show the interruption, including while paused, and exercise each policy.
- [x] Fail an update live and during replay. Check both strict stops and Continue warnings.
- [x] Duplicate a plot event and confirm one point is appended. Skip a sequence and confirm processing stops.
- [x] Exceed the pause limit and require a reload. Below the limit, replay every received update in order.
- [x] Confirm idle heartbeats reach page code and a timeout marks the feed stale.
- [x] Confirm detected input edits and a previous automatic attempt block automatic reload.

- [ ] Repeat browser checks in Safari and on Windows before release.

## Verified live tables

**V1 and E4 implemented.** See [the API and message format](REFERENCE.md#optional-live-table-verification),
[the publisher](examples/LiveData/verified_pnl.py) and
[the walkthrough](examples/README.md#verified-pl).

The publisher owns the table. Each grid revision describes one committed
batch. The SSE ID tracks connection delivery separately. The browser checks
the initial snapshot, then applies queued updates and verifies checkpoints
at the exact revision before continuing. Idle checks leave the revision
unchanged. Either elapsed time or the number of batches can trigger a check.
There is no universal interval.

[Python](verification.py) and [JavaScript](stream_client.js) sort by key
and column name, encode numbers as binary64 and compute CRC32 over the
same UTF-8 JSON. Tests cover nulls, booleans, Unicode and UTC timestamps.
The demo uses integer cents. Only the complete underlying flat grid is in
scope. Tree grids, pending edits, server-paged subsets, rendering errors
and automatic history recovery remain separate work.

### Acceptance tests for E4 and V1

- [x] With verification disabled, existing publishers and pages need no changes.
- [x] Verify the initial snapshot, then update one row and check the whole table. Changing a server-only column must have no effect.
- [x] Test time alone, count alone and both together with a simulated clock. Confirm both thresholds reset after either fires.
- [x] Verify an idle table with a standalone checkpoint without advancing its revision.
- [x] Sort, filter and reorder columns without a false alarm.
- [x] Drop one update, delete a row or change two values while preserving the total. Detect each case.
- [x] Pause at revision 100, queue 101–120 and a checkpoint at 110, then resume. Check 110 before applying 111. Repeat with 107 missing.
- [x] Stop heartbeats and simulate a server restart. A stale page must never claim to be current.
- [x] Reload after a mismatch. Clear the warning only after a successful fresh verification.

## Single-user editing

**E2a and F6a · Medium.**

Flapi supplies the editing controls, request and response formats, and
validation feedback. The application authorizes, validates and saves edits.
Ship this milestone independently of multi-user identity and live updates.

[FrameComponent](components/dataframe.py) supports these modes for flat
grids. The [positions walkthrough](examples/README.md#edit-and-save-positions)
uses atomic saves. A rejected batch keeps every draft for correction.

| Mode | Trigger | What the application receives |
|---|---|---|
| `changed_rows` | Save | Modified rows keyed by stable ID, with the changed fields identified |
| `immediate` | Finish editing a cell | One row ID, field and proposed change |
| `all_rows` | Save | The entire frame including filtered rows, with edits identified so untouched values cannot overwrite concurrent changes |

### Required single-user walkthroughs

For both editing milestones, include launch instructions, the Python
handler, sample requests and responses, and reproducible steps using the
same positions dataset.

- [x] **Save and Cancel.** Sort and filter the grid, edit two quantities
  and submit only changed rows. Reject a negative quantity, highlight the
  error and preserve both drafts for correction. Demonstrate Cancel and
  show how switching to full-frame submission changes the payload.
- [x] **Immediate editing.** Commit a cell when editing finishes. Reject
  an invalid edit, restore the last saved value and explain the rejection.

## Local Caddy example

**E5 · Small.**

Bundle a minimal Caddyfile and instructions for creating two local test
accounts. Use HTTPS and forward the authenticated username through the
existing `X-Webauth-User` support. Strip client-supplied identity aliases
and keep the backend on loopback. Confirm that two browser sessions see
their respective identities and an unauthenticated request is refused.

**Step 10 follow-up from the steps 3–6 review.** Scope both generated and
custom settings keys to a stable, trusted user identifier. Keep anonymous
preferences separate. Switch between Bob and George in the same browser
profile and verify that saved filters never cross accounts. Define how to
remove sensitive filter text on logout. A key prefix alone cannot protect
stored data from another person using the same browser profile.

Check that the application sees the external HTTPS scheme and host through
the trusted proxy. Confirm that `require_json_post` accepts legitimate
saves and rejects foreign origins on every backend.

[Local setup](examples/README.md#local-caddy-and-two-users) is optional.
Verified on macOS with Caddy and all three backends. WebKit restored
Bob’s original column width after switching to George and back within
one storage profile. Windows and Linux native runs remain unverified.

## Collaborative editing

**E2b and F6b · Large.**

Build on F6a and E5. Flapi adds live notifications, conflict display and
a standard change record. The application identifies the user, decides
whether to accept a change and owns storage and history retention.

**Step 11 follow-up from the steps 3–6 review.** Return canonical values
after trimming or rounding, then use them in the grid, activity record and
next edit. Lift the current restriction on streaming pages with saved edits
only when Cancel can reconcile rows by stable ID and revision. Test live
inserts, deletions and competing edits during a draft.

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

[Shared positions](examples/README.md#shared-positions) passed the
two-session WebKit walkthrough through both proxies. The disk example
also passed immediate saves, rounding and private rejection in WebKit.
[Automated tests](tests/test_collaborative.py) cover both receipt orders,
drafts during insert and delete, independent columns and rollback when
the history insert fails.

- [x] **Live notification.** In immediate mode, show the other viewer the
  accepted value and who changed it. Rejected edits must stay private.
- [x] **Bob and George in two browser sessions.** Both start at AAPL
  quantity 100. George drafts 200. Bob saves 150. George sees Bob's change
  without losing his draft. Submit the stale edit and show the conflict.
  Retry against the new revision. The activity view should show Bob changing
  100 to 150 and George changing 150 to 200, each exactly once. Repeat with
  different columns and confirm both edits succeed. Verify V1 still passes
  while George has a draft.
- [x] **Replace the demo store.** Start with a single-process in-memory
  example and clearly label simulated identities. Show a persistent variant
  using SQLite with a conditional write and history insert in one transaction.
  Demonstrate a denied edit and confirm it produces no committed change.
  Point out where to plug in the application's identity and permissions.

## Live dashboard

**E3 · Medium.** Combine a positions tree, P&L totals and a rolling chart.
Pause once, resume and confirm the components agree at the same update
number. Show connection and verification status together.

- [x] [Replay grouped ticks](examples/README.md#live-portfolio-dashboard)
  and compare sector totals, verified portfolio revision and plot points
  in WebKit on Flask, FastAPI and Robyn.

**Replay timing, December 27, 2026.** In a hidden macOS WebKit view on
FastAPI, a five-minute pause queued 597 ticks. With timer-based replay,
649 remained after about a minute of catching up. Flapi now uses
`MessageChannel` to yield between batches where supported. In an accelerated
retest we filled the queue with 606 ticks in 11 seconds, then resumed with
new ticks arriving every half second. The queue drained in 3.95 seconds.
The tree, verified totals and plot agreed at revision 617. A separate
automated test checks every tick through replay with timers suppressed.

- [ ] Repeat the full five-minute test with the new scheduler in Safari
  and on Windows. Record the queue size at Resume and time to Live.
  Keep the feed running throughout and check the final tick in all views.

## Downloads

**F1 · Small to medium.** Start with CSV, then add Excel. Test dates.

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

- [x] Test 10,000 rows filtered to 150, a hidden column and a custom sort.
  Verify the three scopes, restricted choices and spreadsheet-safe text.
- [x] [Generate a separate workbook](examples/Grids/downloads.py) on demand.
  Include server-only details and verify both sheets on all three backends.

**Remaining compatibility checks for step 5.** Open both workbooks in
Windows Excel and an independent desktop spreadsheet application. Test
CSV import under a semicolon-delimited locale and verify leading zeros,
long text identifiers and date-like strings.

## Grid settings

**F2 · Medium.** Restore sorting, filters, column order and widths on
reload. Scope preferences by browser profile, page and named grid.
Authenticated per-user storage remains future work.

- [x] [Save and reset six preferences](examples/README.md#saved-grid-settings)
  on flat grids. Ignore missing fields and keep defaults for new columns.
  Test blocked storage, custom keys and selective persistence.

## Dynamic trees

**F5 · Medium to large.** Add, remove or move positions by key. Recompute
affected totals and preserve selection and expansion for surviving rows.
[Complete snapshots](REFERENCE.md#dynamic-trees) clear selection for
deleted rows and restore surviving selections and expanded branches by key.
Publishers supply the totals. Cell-only updates keep the original behavior.
Preserve every queued snapshot. Dropping intermediate states would lose
transfers during a pause even if the final totals were correct. Revisit
incremental operations if large trees need them.

Routine replay coverage uses the fast deterministic tests in
[tests/test_pause.py](tests/test_pause.py). Long stress runs are manual
diagnostics only. In a one-off macOS WebKit run, a paged 5,000-row tree
caught up on 305 snapshots in order in about 13 seconds after five minutes
paused. The data was synthetic and the page displayed 50 rows.

## Background work

**E6, E7 and F3 · Medium per example.**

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
   The pickle is an application-owned disposable runtime cache. A failed
   save must leave the fresh frame available and the old file intact.
3. On a same-day restart, serve the cache immediately. Show the data
   date and any load error. Demonstrate a cold start, a warm restart
   and a restart on the next business day.

The [daily positions example](examples/README.md#daily-positions) adds
a five-minute worker and a separate daily scheduler using ionbus-utils 1.6.
The framework schedules the returned datetime. The group owns validation,
business dates, retries and atomic cache publication.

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

## Server-side pagination

**F4 · Large.** Load only the requested page. Apply filters and stable
sorting on the server. Show total matches and ignore stale responses
after rapid changes. For F1 and F4, agree on one definition of “all matching rows” so exports
and page totals agree.

**Step 9 verification.** [Server-paged orders](examples/README.md#server-paged-orders)
uses a shared query. Compared 25,000 matching CSV and Excel rows on FastAPI,
Flask and Robyn. A separate CSV generator check consumed 20,000 sequential
rows with a 32 KiB field each, producing 655,588,911 bytes in order. Peak
Python allocations tracked by tracemalloc during that check were under
1 MiB. This measures the generator, excluding HTTP and database overhead.
[Tests](tests/test_paged.py) force a small sheet limit to exercise rollover.

**Original follow-up from the steps 3–6 review.** Move very large exports
to a server-side path with bounded memory. Reuse the authorized, filtered
and sorted query across pages. Test beyond typical browser string limits,
include all matching rows exactly once and respect Excel sheet limits.

**Deferred after steps 7–9.** Consider background jobs for large Excel
files, richer paging controls, multi-column sorts, text filters and
revision-aware queries over changing datasets. The sample is immutable.

## Identity and access

Applies to F2, F3 and F6b.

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

**Configuration.** [Proxy settings](REFERENCE.md#local-proxy-and-identity) let deployments select an identity header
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

## Deployment

**F7 · Large. Schedule last.**

Expand E5 into deployment guidance after the other milestones. Validate
the separate proxy and application hosts in the home lab when available.
Keep infrastructure provisioning outside Flapi. Target one Compose file
for Docker Compose and Podman Compose, testing rootless permissions and
certificate storage. Also cover native services in separate unprivileged
Proxmox LXC containers. Keep the identity interface the same when adding
Google sign-in through OAuth2 Proxy.

- Bundle working `Caddyfile` and `nginx.conf` examples with the package.
  Run the same identity and streaming checks through both proxies.
- Document Caddy setup on macOS, Windows and Linux. Evaluate optional
  generation of proxy configuration with the example server.
- Test configurable identity headers, required users, missing or spoofed
  identities and private job ownership across Flask, FastAPI and Robyn.
- Verify live streaming, pause and replay through the proxy. Confirm
  clients cannot bypass the proxy by connecting directly to Flapi.
- Check interrupted CSV downloads through both proxies, including truncated
  responses, and test time to first byte for large Excel files against
  proxy timeouts.
- Add a Tailscale Serve recipe, a systemd service example and
  optional deployment notes for separate Proxmox LXC containers.

### Local deployment checks · December 27, 2026

The [deployment guide](deployment/README.md) covers both profiles and
the native service setup. The generator is separate from project creation
so normal projects need no proxy files or accounts.

- [x] macOS loopback with Caddy 2.11.9 and Nginx 1.31.11. FastAPI, Flask
  and Robyn passed direct rejection, Basic authentication, spoofed header
  replacement, private job ownership, same-origin saves, two-user edits,
  SSE delivery and a new request after client-side CSV cancellation.
- [x] FastAPI with both proxies. WebKit paused, queued six ticks and
  resumed with verified data. HTTPX detected a truncated CSV stream as a
  protocol error. A 100,000-row workbook reached the first body byte in
  1.13 s via Caddy and 1.16 s via Nginx. Both ZIP files validated. These
  single local measurements are examples, not timeout guarantees.
- [x] Validated the generated Caddyfile, a loopback Nginx configuration
  and both Compose profiles with the standalone Compose CLI.
- [x] Release review follow-up. Retested Nginx with HTTP/2 enabled,
  verified static files and duplicate identity and key headers on all
  three backends. Two-session WebKit checks passed on FastAPI and Robyn.
- [ ] Run both profiles on Docker and rootless Podman after publication.
  Confirm that the non-root app can read its secret and write its cache,
  including existing volumes. Check bcrypt support, TLS renewal, database
  and certificate persistence across recreation.
- [ ] Validate the separate proxy and app hosts, firewall, systemd write
  restrictions, Tailscale hostname and Google account restrictions in
  the home lab.

## Open implementation questions

1. What pause limit is appropriate for typical grids and high-rate plots?
   Measure browser memory use before choosing the default.

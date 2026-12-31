# Flapi backlog

Use this list for unscheduled ideas and review findings. The
[roadmap](ROADMAP.md) tracks work in development order, including the
remaining deployment checks. [Design notes](ROADMAP_DESIGN.md) record
implementation decisions and acceptance criteria.

When a review identifies useful work for later, add a row with the next
unused ID, its origin and any dependency. Keep IDs stable. When work is
scheduled, link the row to its roadmap step. When verified, record the
release and move the row to a completed section. Priorities below are
provisional.

## Features and examples

| ID | Priority | Work and acceptance check | Origin and dependencies |
|---|---|---|---|
| FL-001 | Medium | Resize a Plotly chart when its hidden parent becomes visible. Verify correct dimensions without resizing the window and preserve live points. | 1.4 grid startup review. Reproduce in WebKit and Chromium first. |
| FL-002 | Medium | Explore a tabbed container with a chart and two grids. Switching tabs should preserve state and initialize each widget once. | 1.4 layout discussion. Resolve how a hidden live grid affects the shared stream and test with FL-001. |
| FL-003 | Medium | Offer a latest-only pause option for full snapshot feeds. Resume at the newest complete batch and keep ordered replay as the default. | 1.4 snapshot discussion. Requires a complete snapshot per event. Exclude incremental feeds. |
| FL-004 | Medium | Generate large Excel exports in a background job. Verify download authorization, progress reporting and cleanup of expired files. | [Server-side pagination](ROADMAP.md#9-server-side-pagination). Reuse the authorized query and background jobs. |
| FL-005 | Medium | Explore richer paging controls, multi-column sorting and text filters. Keep the displayed query and exported results consistent. | Steps 7–9 review. Depends on the page endpoint supporting the same query. |
| FL-006 | Medium | Define how to page through a changing dataset without skipped or duplicate rows. Demonstrate how a client handles an expired revision. | Steps 7–9 review. Needs a mutable sample dataset. |
| FL-007 | [Step 17](ROADMAP.md#flapi-15-development-order) · in review | Add a startup cache example with five-minute refreshes and daily rollover. Verify that slow work cannot block unrelated callbacks. | [Background jobs](ROADMAP.md#8-background-jobs). Uses the timers released in ionbus_utils 1.6. |

## Reliability and compatibility

| ID | Priority | Work and acceptance check | Origin and dependencies |
|---|---|---|---|
| FL-008 | Medium | Preserve scroll position when a live grid is hidden again, receives snapshots and reopens. Test with a shorter result set too. | Final 1.4 review. Extend the snapshot view browser test. |
| FL-009 | Medium | Test multiple-row, checkbox and advanced multi-cell selection through reordering and removal. Check visible checkboxes against selected IDs. | Final 1.4 review. Requires real jqWidgets in WebKit and Chromium. |
| FL-010 | Medium | Report incompatible snapshot and verified or collaborative grid options during page preparation. Include the grid name in the error. | Final 1.4 review. Validate nested components after attaching them to the page. |
| FL-011 | Medium | Run the live grid checks on Windows and record browser versions and results for each backend. | [Live feed reliability](ROADMAP.md#1-live-feed-reliability). Requires a Windows test host. |
| FL-012 | Medium | Open both example workbooks in Windows Excel and another spreadsheet application. Test CSV import with a semicolon locale, leading zeros and long identifiers. | [Downloads](ROADMAP.md#5-downloads). Requires desktop spreadsheet applications. |
| FL-013 | Low | Exercise overlapping old and new SSE connections. Confirm that a snapshot feed recovers and an incremental feed reports any gap. | Second 1.4 review. Requires a controlled connection interruption. |
| FL-014 | Low | Restore large cell selections in one rendering pass. Measure redraws and confirm identical selection. | Final 1.4 review. Establish multi-cell coverage in FL-009 first. |
| FL-015 | Low | Skip or throttle download counts while a snapshot grid is hidden. Refresh the count on reveal and verify exported rows. | Final 1.4 review. Measure the cost on a large grid first. |
| FL-016 | Low | Measure memory use during long pauses on high-rate feeds before changing the default queue limit. | [Open design question](ROADMAP_DESIGN.md#open-implementation-questions). Compare replay with FL-003 if available. |
| FL-017 | [Step 15](ROADMAP.md#flapi-15-development-order) · in review | Route SIGTERM, Ctrl+C and authorized HTTP shutdown through one shutdown sequence for Robyn, FastAPI and Flask. Signal background workers, run cleanup callbacks exactly once, stop the server and exit normally. Test each backend in a subprocess with real signals and HTTP requests, including overlapping triggers. Leave the hard deadline to the supervisor by default. | Home lab restart review. Verify the deployed image in step 19. |
| FL-018 | Deferred | Consider a separate, explicitly enabled administrative shutdown endpoint with a 30-second deadline. Exit as soon as cleanup finishes. If cleanup hangs, enforce the deadline independently of callbacks. Test both cases in disposable subprocesses. | Home lab restart discussion. Revisit after FL-017 if standalone deployments need this. |
| FL-019 | [Step 14](ROADMAP.md#flapi-15-development-order) · in review | When integrating ionbus_utils workers, prefix every module-owned worker and dedicated scheduler name with the registered module name and a dot. Build the name centrally at registration and lookup. Test that stopping `Equities.daily_data` leaves `Futures.daily_data` running and that duplicates within one module fail. | Apply to initialize_data scheduling and module shutdown alongside FL-017. |
| FL-020 | Low | Warn if a data callback repeatedly schedules itself in the past while preserving immediate catch-up. | Steps 16–17 review. |
| FL-021 | Low | Evaluate rollback of routes and documentation when an embedder catches a group startup failure. | Steps 16–17 review. |
| FL-022 | Low | Check example source links behind mounts that strip the configured prefix. Cover WSGI SCRIPT_NAME and ASGI root_path before changing path matching. | 1.5 release review. |

# Flapi roadmap

[Unscheduled work and review follow-ups](BACKLOG.md) · [Design notes](ROADMAP_DESIGN.md)

## Flapi 1.5 development order

| Done | Step | Work |
|:---:|---:|---|
| ☑ | 13 | Require ionbus-utils 1.6.0.0 or newer in pip and Conda. |
| ☑ | 14 | [Module workers](REFERENCE.md#module-workers) and dedicated schedulers (FL-019). |
| ☑ | 15 | [Cooperative shutdown](REFERENCE.md#server-shutdown) for Flask, FastAPI and Robyn (FL-017). |
| ☑ | 16 | [Optional data initialization](REFERENCE.md#data-initialization) with a dedicated timer per group. |
| ☑ | 17 | [Daily positions](examples/README.md#daily-positions), five-minute quotes and dependent caches (FL-007). |
| ☑ | 18 | [API notebook](examples/APIs/client.ipynb) with Requests, HTTP Basic, bearer tokens and Cloudflare Access. |
| ☑ | 19 | [Verify scheduled restarts](deployment/README.md#scheduled-restarts-with-rootless-podman) with early exit and supervisor timeout on local Podman. |

Steps 14–15 have local subprocess coverage. Keep the supervisor responsible
for the hard deadline. A forced shutdown endpoint (FL-018) remains deferred.

For step 16, keep route registration in `initialize()`. Let the application
decide if startup must wait for usable data. Its `initialize_data()` returns
the next datetime or `None` to end scheduling. A past time requests an
immediate background refresh. Run slow loads on a dedicated module queue.

For step 17, cache the 3 a.m., 4 a.m. and 5 a.m. stages separately using
atomic writes. Each later stage depends on the earlier stages for that day.
Show a 7 a.m. restart using data prepared by the previous process. Exercise
a cold start, a partial cache and daily rollover without delaying unrelated
callbacks.

For step 19, use one writer per persistent cache directory. Allow enough
startup time for a cold build before the supervisor checks readiness.
It runs before the port opens and before Flapi installs shutdown handlers.
The local test used current Flapi source with ionbus-utils 1.6 in a
disposable 1.4 image. A systemd timer triggered an early clean exit and
a forced stop after 30 seconds in separate runs. Both restarted with a warm
cache and served the daily page through the published port. Verify the
published image and the Proxmox guest lifecycle separately at deployment.

## 1.5 release notes

- Flapi requires `ionbus-utils >= 1.6.0.0`. Endpoint groups can own workers
  and schedule refreshes with [initialize_data](REFERENCE.md#data-initialization).
  Flask, FastAPI and Robyn share the cooperative shutdown sequence.
- `FlapiPage(intro_markdown=...)` renders trusted Markdown below the title.
  Example pages with a known source file link to GitHub, including secondary
  pages with a navigation description. The API guide includes a Python notebook.
- `treegrid_expand` now opens the requested number of levels on initial load.
  Existing callers that set a positive depth will see expanded branches.
  Set it to zero for the previous collapsed view.
- Background job IDs are longer. They include an encoded submission timestamp,
  an underscore and a random UUID component. Anyone with the URL can infer
  the submission time. Lookup still requires the job owner. Treat IDs as opaque.
- Route-only group initialization failures now log at WARNING. Groups using
  `initialize_data` propagate startup failures.

## Earlier development order

| Done | Step | Work |
|:---:|---:|---|
| ☑ | A | [Live tree tutorial](examples/README.md#live-tree-grid) |
| ☑ | B | [Live plots tutorial](examples/README.md#live-plots) |
| ☑ | C | [One form controlling two grids and a chart](examples/README.md#one-form-two-grids-and-a-chart) |
| ☑ | 1 | [Live feed status and missed update detection](#1-live-feed-reliability) |
| ☑ | 2 | [Optional checksums for live tables](#2-table-verification) |
| ☑ | 3 | [Single-user grid editing](#3-single-user-editing) |
| ☑ | 4 | [Synchronized dashboard pause and replay](#4-live-dashboards) |
| ☑ | 5 | [CSV and Excel downloads](#5-downloads) |
| ☑ | 6 | [Saved grid settings](#6-grid-settings) |
| ☑ | 7 | [Insert, move and delete rows in live trees](#7-dynamic-trees) |
| ☑ | 8 | [Background jobs with progress tracking](#8-background-jobs) |
| ☑ | 9 | [Server-side pagination](#9-server-side-pagination) |
| ☑ | 10 | [Local Caddy setup for two users](#10-local-caddy-setup) |
| ☑ | 11 | [Collaborative grid editing](#11-collaborative-editing) |
| ◐ | 12 | [Caddy and Nginx deployment support](#12-deployment) |

Steps 1–9 can run without a reverse proxy. Steps 10–12 cover authenticated
users, collaborative editing and deployment.
Change ☐ to ☑ when the work is verified.

## Details

### 1. Live feed reliability

Live pages report connection loss and stale feeds. Sequence gaps and
failed updates freeze the display. [Configuration](REFERENCE.md#live-feed-reliability)
and [test coverage](ROADMAP_DESIGN.md#stream-reliability). Verified in
macOS WebKit on all three backends. Windows browser checks remain open.

### 2. Table verification

Publishers can attach a full-table checksum to selected updates.
Try the [P&L demo](examples/README.md#verified-pl) to see a mismatch
freeze the page and reload a verified snapshot. [Verification design (V1, E4)](ROADMAP_DESIGN.md#verified-live-tables)

### 3. Single-user editing

[Edit positions](examples/README.md#edit-and-save-positions) to save changed rows, submit the entire grid or save each edit immediately.
Include Cancel and validation feedback. This should work without a proxy.
[Save modes (F6a, E2a)](ROADMAP_DESIGN.md#single-user-editing)

### 4. Live dashboards

[Pause the live portfolio](examples/README.md#live-portfolio-dashboard)
and replay a positions tree, verified totals and a rolling P&L chart together.
[Dashboard example (E3)](ROADMAP_DESIGN.md#live-dashboard)

### 5. Downloads

[Download orders](examples/README.md#download-orders) as CSV or Excel.
Select a grid scope or request a separate workbook with server-only fills.
[Export options (F1)](ROADMAP_DESIGN.md#downloads)

### 6. Grid settings

[Save and reset grid settings](examples/README.md#saved-grid-settings)
in the browser for each named grid. [Preferences (F2)](ROADMAP_DESIGN.md#grid-settings)

### 7. Dynamic trees

[Move a holding](examples/README.md#dynamic-tree) between accounts.
Snapshots include recalculated totals and preserve surviving selections
and expanded branches. Removing a selection clears it.
[Tree behavior (F5)](ROADMAP_DESIGN.md#dynamic-trees)

### 8. Background jobs

[Cache opening prices](examples/README.md#opening-prices) across restarts.
[Submit a report](examples/README.md#background-reports) and track the
same job across tabs and reloads within a browser session.
[Background examples (E6, F3, E7)](ROADMAP_DESIGN.md#background-work)

See [Daily positions](examples/README.md#daily-positions) for automatic five-minute refreshes and daily rollover.

### 9. Server-side pagination

[Fetch one page at a time](examples/README.md#server-paged-orders) while filtering and sorting the full dataset
on the server. Generate large exports from the same authorized query
without loading all rows into the browser. [Paging behavior (F4)](ROADMAP_DESIGN.md#server-side-pagination)

### 10. Local Caddy setup

[Try two local users with Caddy](examples/README.md#local-caddy-and-two-users).
Verify that Bob and George see their own identities in separate sessions.
Isolate saved settings by authenticated user and test account switching in
a shared browser profile. Check same-origin saves through HTTPS.

### 11. Collaborative editing

Try [Shared positions](examples/README.md#shared-positions) as Bob
and George. Compare Save and immediate mode, resolve competing edits
and switch between in-memory and persistent SQLite storage.
[Two-browser checks (F6b, E2b)](ROADMAP_DESIGN.md#collaborative-editing)

### 12. Deployment

[Generate a local Compose directory](deployment/README.md) or configure
native services. Both proxies passed the local backend and browser checks.
The remaining work is to run the two Compose profiles with Docker and
rootless Podman and validate separate hosts and sign-in in the home lab.
[Results and remaining checks (F7)](ROADMAP_DESIGN.md#deployment)

[Full design notes and acceptance tests](ROADMAP_DESIGN.md) ·
[Open implementation questions](ROADMAP_DESIGN.md#open-implementation-questions)

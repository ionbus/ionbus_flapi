# Changelog

## Unreleased

### Added

- Copied examples track file versions and local edits. Refresh them with
  `--update-examples`, preview with `--dry-run`, or overwrite with `--force`.
- The example directory shows the Flapi version and links to release and
  main branch source files.
- Markdown components follow light, dark and system themes. The Layout
  example includes a report and its Markdown source.

### Fixed

- Verified identity now requires the configured proxy key. Robyn protects
  static files in verified mode. FastAPI rejects unverified WebSockets.
- Existing projects using unversioned static directories retain their
  local paths when asset settings are omitted.
- Exports handle missing values, invalid Excel control characters and
  timezone-aware dates. Failure before the first chunk returns HTTP 500
  by default. FastAPI prepares that chunk in a worker thread.
- Collaborative saves reconcile delayed events using transaction IDs.
  Reloading restores the last 50 activity entries.

### Deployment validation

- Nginx enables HTTP/2 and a 16 MiB request limit. The example app
  container uses a non-root user. Both Compose profiles passed config
  validation. Live Docker, Podman and separate-host trials are pending.

### Added

- [Browser library selection](REFERENCE.md#host-the-browser-libraries-locally)
  supports `asset_source: auto`, `local` and `cdn`. Startup logs the selected
  source and installed versions in use. Existing per-library settings
  still work when `asset_source` is omitted.

- [Collaborative editing](examples/README.md#shared-positions) preserves
  drafts across verified updates, attributes accepted changes and lets
  users resolve conflicts. The example uses SQLite in memory or on disk.
- [Deployment templates](deployment/README.md) include Caddy and Nginx
  profiles for Compose, a systemd service and native deployment guidance.
  Generate a private trial directory with `python -m ionbus_flapi.setup_deployment lab`.

- [Local Caddy setup](examples/README.md#local-caddy-and-two-users)
  provides two test accounts, a verified request identity, per-user
  grid preferences and report ownership across all three backends.

- Live trees accept complete snapshots for inserts, moves and removals.
  See `LiveData/dynamic_tree`.
- `JobStore` tracks progress and results by owner. Try `LiveData/reports`
  and the separate startup cache in `LiveData/opening`.
- `PagedFrameComponent` and `StreamDownloadResponse` support server-side
  paging and large exports. Try `Grids/PagedOrders`.

- `csv_chunks`, `xlsx_chunks` and `append_xlsx_row` protect text in
  spreadsheet exports. The CSV helper includes a UTF-8 BOM.
- `set_cookie` accepts session lifetime, HttpOnly, Secure and SameSite
  options across all backends. SameSite defaults to Lax.

### Changed

- New `--empty` projects put the Hello page in `Main/endpoints.py`.
  The default route for `my_app` is now `/My_App/Main/Hello`.

- Flask API error dictionaries now use the same HTTP status and message
  as FastAPI and Robyn.
- Server shutdown cancels queued jobs and signals active work at progress
  callbacks. The example uses a per-session limit and keeps fresh opening
  prices available when saving to the project cache fails.

## 1.1.0.0 — 2026-12-27

### Added

- `python -m ionbus_flapi.setup_project my_app --empty` creates a local
  FastAPI server with `config/local.yaml` and one Hello page. The
  [quick start](readme.md#quick-start) covers both project choices.

- [Named grids](REFERENCE.md#saved-grid-settings) can save column layout,
  sorting, filters and page size in the browser. Try `Grids/SavedSettings`
  to restore preferences and reset the grid to its Python defaults.

- [Grid downloads](REFERENCE.md#grid-downloads) support CSV and Excel with
  configurable scopes. `DownloadResponse` serves generated attachments.
  `Grids/Downloads` demonstrates a separate workbook with server-only rows.

- [Live dashboards](REFERENCE.md#synchronized-dashboard-updates) can group
  multiple updates into one replayable tick. Try `LiveData/dashboard` for
  a positions tree, verified totals and a rolling P&L chart.

- [Grid editing](REFERENCE.md#saving-grid-edits) supports Save and Cancel,
  whole-frame submission, immediate saves and per-cell validation errors.
  Try the three modes in `Grids/EditPositions`.

- [Live table verification](REFERENCE.md#optional-live-table-verification)
  checks a complete grid against its publisher at a chosen update or time
  interval. The P&L demo shows how to detect two offsetting errors.

- Live pages show connection status and a Reload button on interruptions.
  Stream managers support `on_disconnect`, `stale_after` and `max_pending`.
  Duplicate events are ignored. Sequence gaps, new stream IDs and queue
  overflow stop playback until a fresh page loads.

- [Live plots](examples/README.md#live-plots) demonstrate rolling price
  lines and candlesticks. Plot messages accept an optional `MaxPoints`.
- [Live tree grids](examples/README.md#live-tree-grid) use
  `EventStreamTypes.TREE_GRID` to update existing cells by row key.

### Fixed

- Replay uses browser message events where available so throttled timers
  in background tabs do not hold up queued dashboard updates.

- The positions example guards JSON saves with `@require_json_post`.
  Grid saves time out after 30 seconds by default. Saved editors reject
  streaming pages and downloads flag unsaved changes.
- Saved settings include a version, clear invalid data and indicate
  restored filters. Flapi caches the bundled grid scripts.
- Attachments set `nosniff`. The full report route requires openpyxl.
  Browser Excel exports normalize fractional seconds to milliseconds.

- Custom stream clients work without HTML controls. Older verification
  checkpoints already covered by the snapshot are ignored.
- A brief disconnect can recover within `reconnect_grace` when stream ID
  and sequence agree. Automatic reload rearms after 60 healthy seconds.

### Changed

- The pip `all` extra and Conda/Pixi `ionbus-flapi-all` now include
  Matplotlib and openpyxl so both quick starts work from one install.
  Robyn remains optional.

- `broadcast_event` now raises on invalid JSON including NaN in the
  publisher before enqueuing any part of the batch. Use `frame_records`
  to normalize DataFrame values.
- Ordinary Continue pages warn and skip failed updates. Verified pages
  and stricter policies stop on errors. Verified grids require an explicit
  string name. The stream controls now appear below the page title.

- Pause now buffers incoming stream messages in the browser. Resume replays
  every queued update in order across plots, grids, trees and text displays.

- `--example` now creates a project offline with CDN browser libraries.
  Add `--local-assets` to download them during setup or run
  `python -m ionbus_flapi.download_javascript` separately.
- The equity and color grid samples now use Parquet. The multi-frame
  L2 sample remains a compressed pickle.

### Breaking changes

- `--example --link` and `ionbus_flapi.link_examples` now require Git
  and a Flapi submodule checkout. Use `--example` for independent copies.

### Fixes

- Generate valid stream handlers when pause controls are disabled.

- Keep the previous app, configuration and routing active if backend
  construction or routing setup fails.
- Show Git errors when checking a submodule and accept Windows and
  POSIX-style Git paths.
- Keep ordinary text boxes with `values=[]` free of automatic suggestions
  and placeholder text.
- Validate local asset pins before replacing the active server, configuration
  or routing provider. A failed pin leaves the previous server intact.
- Allow a missing or incomplete jQuery UI installation unless explicitly
  requested in `asset_versions`.
- Identify the npm package and version when a SHA-512 checksum is missing.
- Restore the default choice for ordinary dropdowns with `values=[]`.
  Dependent suggestion targets still start empty.

## 1.0.0.0 — 2026-12-24

### Breaking changes

- Removed `setup_project --example` options `--ref` and `--source`.
  The example sources now match the installed Flapi version.

### Added

- Ship the [example sources and data](examples/README.md) in every install.
- Use `python -m ionbus_flapi.setup_project dev_demo --example --link`
  to [link the bundled examples](REFERENCE.md#link-examples-for-development)
  or `python -m ionbus_flapi.link_examples` in an existing checkout.
- Install browser libraries side by side. Startup selects the newest
  complete local version per library unless pinned in YAML with
  `asset_versions`.

## 0.3.0.0 — 2026-12-24

### Added

- Added `ionbus-flapi[example]` and `setup_project --example` to
  download a demo server from GitHub.
- JavaScript forms can [refresh dependent choices](REFERENCE.md#dependent-choices-in-javascript-forms)
  from a POST endpoint with `js_suggest_function` and `js_suggest_fields`.
- Opt in to [two-axis scrolling](REFERENCE.md#two-axis-scrolling-and-frozen-panes)
  with `FrameComponent(..., two_axis_scroll=True)`.
- Added `setup_project --local-assets` and `python -m ionbus_flapi.setup_assets`.
  Local hosting can select newer jQuery and Plotly.js releases than
  the CDN defaults.

### Fixes

- Render `FlapiPage` subclasses such as `FlapiForwardPage` as HTML on
  Flask, FastAPI and Robyn. This fixes the invalid response body error
  when forwarding to a new chat.

## 0.2.1.0 — 2026-12-23

### Changed

- Switched pip and Conda packaging to IonBus Build. Both builds use
  `pyproject.toml` to generate release metadata.

## 0.2.0.0 — 2026-12-13

### Breaking changes

- For FastAPI with Dash, replace the pip extra `[fastapi,dash]` with
  `[fastapi-dash]`. Only the FastAPI integration needs `a2wsgi`.
  The `all` extra still installs it. Existing Conda bundles are unchanged.
- With `use_proxy` enabled, Flask and FastAPI now verify direct Dash
  requests, LiveData and other HTTP routes before dispatch. Denied
  requests return HTTP 403, including requests for missing paths.
- Flapi's Flask query dictionaries now keep the last value of a repeated
  parameter, matching FastAPI and Robyn.

### Added

The new `ionbus-flapi-robyn` Conda metapackage installs Flapi and Robyn
where conda-forge supplies a compatible binary. The pip and Conda `all`
bundles still include Flask, FastAPI and Dash. Requiring Robyn would
block installation on platforms such as Apple Silicon with Conda.
For all three servers and Dash, use `ionbus-flapi[all,robyn]` or combine
`ionbus-flapi-all` and `ionbus-flapi-robyn`. See the
[platform instructions](INSTALL.md#why-robyn-is-separate).

Select the experimental Robyn backend with `app_type: robyn` after installing
`ionbus-flapi[robyn]`. It serves pages, APIs and LiveData without Flask or
FastAPI. Install `ionbus-flapi[robyn,dash]` for experimental in-process
Dash support on the same port.

### Fixes

The Dash bridge forwards only the selected proxy identity. Alternate
header spellings can no longer contribute additional identity values
during WSGI conversion.

Robyn installations accept patch releases from 0.88.0 up to, but
excluding, 0.89.

Dash iframes opened through a wrapper URL ending in a slash now resolve
sibling app names correctly. Site-root paths retain their leading slash.
Pass raw query parameter values to `DashComponent` because it now handles
URL encoding.

The Robyn Dash adapter preserves repeated request cookies and list-valued
headers when forwarding requests to Flask.

The index now renders ungrouped routes on all backends and respects
`show_in_dir=False` for hidden routes.

## 0.1.0.0 — 2026-12-12

### Breaking changes

The base `ionbus-flapi` package no longer installs Flask, FastAPI, Dash or
their server dependencies. To keep Flask, FastAPI and Dash, use
`ionbus-flapi-all` with Conda or Pixi, or `ionbus-flapi[all]` with pip.
For one server, install `ionbus-flapi-flask` or `ionbus-flapi-fastapi`
with Conda or Pixi. These correspond to the pip extras `[flask]` and
`[fastapi]`. See the [installation guide](INSTALL.md).
The YAML `app_type` setting still defaults to `flask`.

### Added

`ionbus-flapi-flask-dash` installs Flask, Waitress and Dash without FastAPI.
The matching pip command is `pip install "ionbus-flapi[flask,dash]"`.

### Fixes

Unknown URLs now return HTTP 404 on Flask and FastAPI while retaining the
custom error page and home link.

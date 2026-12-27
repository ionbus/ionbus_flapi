# Flapi roadmap

## Proposed development order

| Done | Step | Work |
|:---:|---:|---|
| ☑ | A | [Live tree tutorial](examples/README.md#live-tree-grid) |
| ☑ | B | [Live plots tutorial](examples/README.md#live-plots) |
| ☑ | C | [One form controlling two grids and a chart](examples/README.md#one-form-two-grids-and-a-chart) |
| ☑ | 1 | [Live feed status and missed update detection](#1-live-feed-reliability) |
| ☑ | 2 | [Optional checksums for live tables](#2-table-verification) |
| ☐ | 3 | [Single-user grid editing](#3-single-user-editing) |
| ☐ | 4 | [Collaborative grid editing](#4-collaborative-editing) |
| ☐ | 5 | [Synchronized dashboard pause and replay](#5-live-dashboards) |
| ☐ | 6 | [CSV and Excel downloads](#6-downloads) |
| ☐ | 7 | [Saved grid settings](#7-grid-settings) |
| ☐ | 8 | [Insert, move and delete rows in live trees](#8-dynamic-trees) |
| ☐ | 9 | [Background jobs with progress tracking](#9-background-jobs) |
| ☐ | 10 | [Server-side pagination](#10-server-side-pagination) |
| ☐ | 11 | [Caddy and Nginx deployment support](#11-deployment) |

A–C use existing features. Steps 1–11 add new capabilities.
Change ☐ to ☑ when the work is verified.

## Details

### 1. Live feed reliability

Live pages report connection loss and stale feeds. Sequence gaps and
failed updates freeze the display. [Configuration](readme.md#live-feed-reliability)
and [test coverage](ROADMAP_DESIGN.md#stream-reliability). Verified in
macOS WebKit on all three backends. Windows browser checks remain open.

### 2. Table verification

Publishers can attach a full-table checksum to selected updates.
Try the [P&L demo](examples/README.md#verified-pl) to see a mismatch
freeze the page and reload a verified snapshot. [Verification design (V1, E4)](ROADMAP_DESIGN.md#verified-live-tables)

### 3. Single-user editing

Save changed rows, submit the entire grid or save each edit immediately.
Include Cancel and validation feedback. This should work without a proxy.
[Save modes (F6a, E2a)](ROADMAP_DESIGN.md#single-user-editing)

### 4. Collaborative editing

First, [set up two local users with Caddy (E5)](ROADMAP_DESIGN.md#local-caddy-example).
Then show who changed each value and let users resolve competing edits
without losing their drafts. [Two-browser example (F6b, E2b)](ROADMAP_DESIGN.md#collaborative-editing)

### 5. Live dashboards

Extend the existing pause and replay controls across a positions tree,
P&L totals and a chart. Verify that all three agree after catching up.
[Dashboard example (E3)](ROADMAP_DESIGN.md#live-dashboard)

### 6. Downloads

Let users choose CSV or Excel and select the current view, filtered data
or all available data. Allow developers to limit those choices per grid.
[Export options (F1)](ROADMAP_DESIGN.md#downloads)

### 7. Grid settings

Remember filters, sorting, column order and widths between visits.
Include a reset option. [Preferences (F2)](ROADMAP_DESIGN.md#grid-settings)

### 8. Dynamic trees

Support structural changes alongside existing cell updates. Recalculate
parent totals and preserve selection and expansion for surviving rows.
[Tree behavior (F5)](ROADMAP_DESIGN.md#dynamic-trees)

### 9. Background jobs

Start with a slow startup load and reuse its local cache on restart.
Then let users submit a report and follow the same job ID across pages
and reloads. [Background examples (E6, F3, E7)](ROADMAP_DESIGN.md#background-work)

Automatic five-minute refreshes and daily rollover are deferred until
`ionbus_utils` provides timer callbacks.

### 10. Server-side pagination

Fetch one page at a time while filtering and sorting the full dataset
on the server. [Paging behavior (F4)](ROADMAP_DESIGN.md#server-side-pagination)

### 11. Deployment

Validate [identity forwarding](ROADMAP_DESIGN.md#identity-and-access) and
live streaming through Caddy and Nginx in the home lab. Package working
configurations for both. [Deployment plan (F7)](ROADMAP_DESIGN.md#deployment)

[Full design notes and acceptance tests](ROADMAP_DESIGN.md) ·
[Open implementation questions](ROADMAP_DESIGN.md#open-implementation-questions)

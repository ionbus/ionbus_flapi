# Ionbus Flapi reference

[Quick start](readme.md#quick-start) · [Installation options](INSTALL.md) ·
[Example walkthroughs](examples/README.md)

- [Setup script](#setup-script) and [manual setup](#build-a-server-by-hand)
- [Browser library sources and versions](#host-the-browser-libraries-locally)
- [Core concepts](#core-concepts), [grids](#dataframes-with-framecomponent) and [forms](#forms)
- [API endpoints](#api-endpoints), [requests](#request-context) and [cookies](#cookies)
- [Local proxy and identity](#local-proxy-and-identity)
- [Themes](#themes), [directory structure](#directory-structure) and [Dash](#dash-integration)
- [Server shutdown](#server-shutdown) and [live data](#real-time-data-streaming)
- [URL utilities](#url-utilities) and [maintainer releases](#maintainer-releases)

## Build a server by hand

### 1. Create a Config File

Create `config/local.yaml`:

```yaml
app_type: fastapi  # or "flask" or "robyn"
host: 127.0.0.1
port: 5080
proxy_prefix: MyApp
asset_source: auto
title: My Application
```

### 2. Create an Endpoint Module

Create `MyEndpoints/endpoints.py`:

```python
from __future__ import annotations

from ionbus_flapi import FlapiPage, HtmlComponent, register_endpoint

MODULE_NAME = "MyEndpoints"
HTML_DESCRIPTION = "<li>My custom endpoints.</li>"


def initialize() -> None:
    """Initialize endpoints in this module."""
    register_endpoint(
        MODULE_NAME,
        "HelloWorld",
        hello_world_endpoint,
        ep_description="A simple hello world example.",
    )


def hello_world_endpoint() -> FlapiPage:
    """Display a hello world page."""
    return FlapiPage(
        title="Hello World",
        objects=[
            HtmlComponent(html="<h2>Hello, World!</h2>"),
            "<p>This is my first Flapi endpoint.</p>",  # strings work too
        ],
    )
```

### 3. Create the Main App

Create `app.py`:

```python
from __future__ import annotations

import sys
from ionbus_flapi import initialize, register_endpoint_group, serve

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise RuntimeError("Must provide .yaml config file")

    initialize(sys.argv[1])

    import MyEndpoints.endpoints

    register_endpoint_group(
        MyEndpoints.endpoints.initialize,
        MyEndpoints.endpoints.MODULE_NAME,
        MyEndpoints.endpoints.HTML_DESCRIPTION,
    )

    serve()
```

### 4. Run

```bash
python app.py config/local.yaml
```

Visit `http://localhost:5080/MyApp/` to see your endpoints.

## Core Concepts

### FlapiPage

The main container for building HTML pages:

```python
from ionbus_flapi import FlapiPage

page = FlapiPage(
    title="My Page",
    intro_markdown="Select a **ticker** to filter the report.",
    objects=[...],           # List of components or strings
    theme_toggle=True,       # Show theme toggle button
    refresh_in_seconds=30,   # Auto-refresh interval
)
```

Use `intro_markdown` for a short explanation below the title and above any
stream controls. Flapi removes common indentation and applies the page theme.
The first line may start immediately after the opening quotes. Subsequent
lines follow Python docstring indentation. Use fenced code blocks so
indentation cleanup preserves code samples.
Keep this trusted text alongside the handler. Markdown accepts raw HTML,
so keep untrusted request values out of it. Use a separate Markdown file
for a longer guide. The short `ep_description` remains the navigation label.

### Components

Components are objects that render to HTML. Available components:

| Component | Description | Example |
|-----------|-------------|---------|
| `HtmlComponent` | Raw HTML | `HtmlComponent(html="<h1>Title</h1>")` |
| `FrameComponent` | JQX Data Grid | `FrameComponent(frame=df)` |
| `PlotlyComponent` | Plotly Chart | `PlotlyComponent(plotly_obj=fig)` |
| `ImageComponent` | Base64 Image | `ImageComponent(encoded_image=b64)` |
| `MarkdownComponent` | Markdown Text | `MarkdownComponent(text="# Hello")` |
| `FormComponent` | HTML Forms | See Forms section |
| `ColumnsContainer` | Grid Layout | `ColumnsContainer(obj1, obj2)` |
| `Container` | Vertical Stack | `Container([obj1, obj2])` |

### Automatic Type Conversion

FlapiPage automatically converts common types to components:

- `str` -> `HtmlComponent`
- `list/tuple` -> `Container`
- `pd.DataFrame` -> `FrameComponent`
- `go.Figure` (Plotly) -> `PlotlyComponent`

```python
# These are equivalent:
FlapiPage(objects=[HtmlComponent(html="<p>Hello</p>")])
FlapiPage(objects=["<p>Hello</p>"])
```

### Layouts with ColumnsContainer

Place components side-by-side:

```python
from ionbus_flapi import ColumnsContainer

# Two equal columns
ColumnsContainer(chart1, chart2)

# Custom column widths
ColumnsContainer(
    chart1, chart2, chart3,
    column_desc="1fr 2fr 1fr"  # Middle column is 2x wider
)
```

### DataFrames with FrameComponent

Display pandas DataFrames as sortable, filterable grids:

```python
from ionbus_flapi import FrameComponent

frame = FrameComponent(
    frame=df,
    sortable=True,
    filterable=True,
)

# Configure columns
frame.format_dict = {
    "price": {"width": 100, "cellsformat": "D2"},
    "name": {"width": 200},
}

# Add sum row
frame.sum_columns = ["price", "quantity"]
```

#### Saved grid settings

Give each grid a stable, descriptive name unique on the page. A name
keeps preferences attached to the same grid when the page layout changes.
Flapi requires an explicit nonempty string `name` for `save_settings`.
Saving is off by default and available on flat jqxGrid tables.

```python
grid = FrameComponent(
    positions,
    name="Positions",
    save_settings=True,
    sortable=True,
    filterable=True,
    page_size=25,
    page_size_options=[10, 25, 50],
)
```

Use `True` to remember all six preferences, or pass a list to select
which ones persist. For example, omit filters when search values may be
sensitive.

```python
grid = FrameComponent(
    positions,
    name="Positions",
    sortable=True,
    save_settings=["column_order", "column_widths", "sorting"],
    settings_key="portfolio_positions",
)
```

| Preference | What survives reload |
|---|---|
| `column_order` | Dragged column order |
| `column_widths` | Resized widths |
| `column_visibility` | Choices in the Columns menu |
| `sorting` | Sort field and direction |
| `filters` | Active filter conditions and values |
| `page_size` | Rows per page on a paged grid |

Sorting, filtering and paging must be enabled on the grid to use those
preferences. **Reset Settings** clears this grid's saved entry and restores
the configured defaults for the enabled preferences. Removed columns are
ignored. Added and renamed fields start with their Python defaults.

Preferences live in the browser profile's `localStorage`. The default key
uses the URL path and grid name, for example
`ionbus_flapi:/Example_Flapi/Grids/Positions:Positions`. Query parameters
do not change it. An optional `settings_key` replaces both parts, so use
a unique value unless grids should share preferences on the same origin.
An explicit grid name is still required. Browser profiles are independent.
People sharing a profile can see each other's saved filters. Restoring filters
shows a notice above the grid. If storage is blocked the grid still works
and shows a warning. Invalid or incompatible saved settings are cleared.
Unversioned preferences remain readable.

Try [Saved grid settings](examples/README.md#saved-grid-settings).

#### Grid downloads

Pass `downloads=True` to a flat `FrameComponent` to let the user choose
CSV or Excel (.xlsx). The browser builds the file locally from the grid.
No extra JavaScript download or server callback is required.

| `download_scopes` choice | Rows | Columns |
|---|---|---|
| `current` (default selection) | Matching rows across pages in grid sort order | Visible columns in display order |
| `filtered` | Same matching rows and order | Includes hidden columns |
| `all` | All bound rows before filtering | Includes hidden columns |

All scopes exclude columns marked `exportable=False` in `format_dict`.
Hidden or excluded data is still accessible in the browser. Omit sensitive
columns from the DataFrame before rendering it.

```python
grid = FrameComponent(
    orders,
    name="Orders",
    downloads=True,
    download_formats="csv",
    download_scopes=["current", "filtered"],
    format_dict={"Notes": {"exportable": False}},
)
```

Use `"csv"` or `"xlsx"` individually or omit `download_formats` to offer
both. A single choice omits its selector. The toolbar shows the row count
and warns when hidden columns are included. Exports use cell values, not
display formatting. CSV guards formula-like text with an apostrophe.
Excel writes strings as text and supports typed Python dates and timestamps.
Timezone-aware timestamps use UTC. Timestamps without an offset keep
their wall time. Excel export truncates fractional seconds to milliseconds.

For identifiers like `00123`, long account numbers or text such as `1-2`,
send strings from Python and choose **Excel**. Spreadsheet programs may
convert even quoted CSV fields to numbers or dates. Flapi writes
comma-separated CSV. If a spreadsheet expects semicolons, import the file
with comma as the delimiter and set identifier columns to text. If you
also enable saved editing, grid exports can include unsaved changes. The
download bar warns when there are drafts.

#### Server-generated reports

For data outside the browser, register a separate endpoint and link to it
using `prepare_route`. The handler can return any generated bytes with
`DownloadResponse`. For example, given a completed openpyxl workbook:

```python
from io import BytesIO
from ionbus_flapi import DownloadResponse

def workbook_download(workbook):
    output = BytesIO()
    workbook.save(output)
    return DownloadResponse(
        output.getvalue(),
        "orders.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
```

The response sets attachment and private no-store headers on Flask,
FastAPI and Robyn. Apply access rules in the handler and treat untrusted
text as literal cells. The response holds the generated file in memory.
See [Download orders](examples/README.md#download-orders) for a working
two-sheet report alongside the three browser scopes.

#### Saving grid edits

`editable=True` alone keeps edits in the browser. To save to a Python
handler, register a POST route and give the grid a stable row key.
Use `@require_json_post` on the handler to guard same-origin browser writes.

```python
from ionbus_flapi import get_request_context, require_json_post

@require_json_post
def save_positions():
    # Implement authorization, validation and storage in your application.
    return save_authorized_positions(get_request_context().json)

register_api_endpoint("Grids", "save_positions", save_positions, methods=["POST"])
grid = FrameComponent(
    frame=positions,
    editable=True,
    update_id="Symbol",
    save_endpoint=prepare_route("Grids", "save_positions"),
    save_mode="changed_rows",
    save_timeout=30,
)
```

The key is read-only and must contain unique strings or JavaScript-safe
integers. Use `format_dict={"Price": {"editable": False}}` to lock other
columns. These single-user modes require a flat grid without a live
stream. For shared data use [collaborative saves](#collaborative-grid-saves).

The decorator checks for POST and `application/json`. It requires a
matching `Origin` or `Sec-Fetch-Site: same-origin` and rejects conflicting
headers. When using a proxy, preserve the public scheme and host using
trusted server configuration. The helper performs no authentication or
authorization. Other endpoints keep their existing request handling.

`save_timeout` is in seconds and defaults to 30. If the timeout expires,
the grid unlocks. Batch modes keep drafts and immediate mode restores
the previous value. The server may have committed the edit before the
timeout, so reload to confirm before retrying. A successful response
currently assumes the server stored the exact submitted values.

| Save mode | When sent | Contents of `rows` |
|---|---|---|
| `changed_rows` (default) | Save | Edited rows, even when filtered out |
| `all_rows` | Save | All rows in the original order |
| `immediate` | Each completed cell edit | Omitted |

Every request includes `mode`, `key` and `changes` with `id`, `field`,
`old` and `new` for each edited cell. The application must authorize
changes, validate them and save the batch atomically. Return
`{"ok": true}` only after saving all changes. On rejection return
`{"ok": false, "message": "…"}` or include `errors` with `id`, `field`
and `message` per cell. Batch modes keep drafts for correction or Cancel.
Immediate mode restores the saved value. If a response is lost, reload
to check what the server actually saved.

See [Edit and save positions](examples/README.md#edit-and-save-positions)
for the handler, sample payloads and walkthrough.

#### Collaborative grid saves

[Shared positions](examples/README.md#shared-positions) uses a different
save contract. Create the snapshot and render the page under the same
lock used to publish changes. Use a named flat grid and a GRID stream
with `include_pause=False` and `on_disconnect="freeze"`.

```python
grid = FrameComponent(
    frame, name="Shared", editable=True, collaborative=True,
    update_id="Symbol", verify_key="Symbol",
    revision=revision, cell_history=latest_changes,
    save_endpoint=prepare_route("Grids", "save_shared"),
    save_mode="changed_rows",
)
```

- `revision` is the global snapshot revision. Supply `cell_history` as
  the latest committed change for each changed cell plus any recent
  activity, deduplicated and sorted by ascending revision. The last 50
  entries are visible. Untouched cells start at revision zero.
- **Save** sends each draft separately. `immediate` sends on completion
  of an edit. `all_rows` is unsupported. A sample request follows.

  ```json
  {"id":"AAPL","field":"Quantity","old":100,"new":150.3,"revision":0,
   "transaction_id":"42e3d8ea5294411bb73302b882d4e1a5"}
  ```

  Check the original value and per-cell revision atomically. Derive the
  actor from `get_request_context().authenticated_user` and check access
  on every write. Use `require_json_post` on the POST handler.
- Return `{"ok":true,"change":record}` and broadcast one ordered grid
  delta containing `Change: record`, the same global `Revision`, the full
  committed row in `Rows`, `UpdateId`, `GridName`, and the V1 checksum
  of the complete committed frame. The first accepted edit might be

  ```json
  {"revision":1,"actor":"bob","timestamp":"2026-12-27T15:30:00+00:00",
   "id":"AAPL","field":"Quantity","old":100,"new":150,
   "transaction_id":"42e3d8ea5294411bb73302b882d4e1a5"}
  ```

- Echo the browser's 32-character hexadecimal `transaction_id` on success
  in both the reply and the event. This ID correlates one save attempt
  with its notification. Always check permissions and revisions separately.
  A matching event clears the draft even after an HTTP timeout. Changing
  the draft invalidates the pending ID. Retrying creates a new ID.
  If the earlier save succeeded but its notification arrives after
  the retry, check the activity list and choose **Use latest** when
  the committed value is correct.
- The response acknowledges the edit. The ordered stream updates the
  verified data and activity exactly once. The browser displays a separate
  copy with drafts overlaid by stable ID. Inserts and deletes can use
  ordinary verified row deltas. Use new IDs for new entities. A deleted
  row's draft can be dismissed and cannot be resubmitted.
- Return `{"ok":false,"message":"…","conflict":latest_record}` on a
  stale edit. Omit `conflict` on a denial. Neither rejection broadcasts.
  Retry checks the latest displayed revision again. Reload after a
  verification failure. A timeout without confirmation leaves the draft available to review.

#### Two-axis scrolling and frozen panes

Set `two_axis_scroll=True` on a regular `FrameComponent` to scroll horizontally,
vertically or diagonally with a trackpad. With a mouse, hold Shift while
scrolling to move sideways. The option defaults to `False` and applies to
one grid at a time. Tree grids do not support it.

For a spreadsheet layout, give the grid a height so the column headers
stay visible as the rows scroll. Limit its width so wide tables scroll
inside the grid. Pin the row label column separately to keep it on the left.

```python
import pandas as pd
from ionbus_flapi import FrameComponent

df = pd.DataFrame({
    f"Col{i}": [i * row for row in range(1, 101)]
    for i in range(1, 51)
})
df.insert(0, "Row", [f"Row {i}" for i in range(1, 101)])

grid = FrameComponent(
    frame=df,
    grid_width="100%",
    grid_height=560,
    two_axis_scroll=True,
)
grid.format_dict = {"Row": {"width": 110, "pinned": True}}
```

The example server demonstrates this at `Grids/FreezePanes`. This works
with the standard grid assets and with [locally hosted libraries](#host-the-browser-libraries-locally).

### Server-side pagination

Use [PagedFrameComponent](components/paged.py) for a read-only grid when
only one page should reach the browser. The DataFrame defines the column
names and types. Its rows are omitted from the HTML.

```python
from ionbus_flapi import PagedFrameComponent, prepare_route
import pandas as pd

grid = PagedFrameComponent(
    pd.DataFrame({"OrderId": pd.Series(dtype="int64"),
                  "Desk": pd.Series(dtype="str"),
                  "Shares": pd.Series(dtype="int64")}),
    name="Orders",
    endpoint=prepare_route("Grids", "OrderPage"),
    filters={"Desk": ["East", "West"]},
    exports={"CSV": prepare_route("Grids", "OrdersCSV")},
    page_size=25,
)
```

Register a GET endpoint that accepts zero-based `offset`, `limit`, `sort`,
`direction` (`asc` or `desc`) and each named filter. Blank means all.
Return JSON like `{"total":1,"rows":[{"OrderId":1,"Desk":"East","Shares":27}]}`.
Count all authorized matches and return only the requested slice. Validate
parameters and add a unique tie-breaker. Changing a selection starts at
offset zero. Late responses cannot overwrite a newer page. After 15 seconds
the page request times out and Retry becomes available. For mutable data,
read the count and page within one database snapshot. Pin the same revision
across requests if page boundaries and exports must agree as data changes.

Pass through layout and interaction options such as `grid_height`,
`grid_width`, `selection_mode`, `two_axis_scroll`, `row_hook` and
`column_hooks`. Client-side sorting, filtering, editing and downloads
would only operate on one page and are disabled.

For large exports, configure `exports` to link directly to server routes.
Each receives the filters and sort without the page bounds. Apply the same
authorization there. Return `StreamDownloadResponse(chunks, filename, content_type)`
where `chunks` yields bytes. Resolve request identity before iteration.
By default Flapi reads the first chunk before sending attachment headers.
A failure at that stage returns HTTP 500. FastAPI does this in a worker
thread. Pass `prime=False` only if you need headers sent immediately and
accept that even an initial generation error may leave a partial download.
The [paged orders example](examples/README.md#server-paged-orders) writes
CSV incrementally and spools write-only Excel workbooks to temporary disk,
repeating the header every 1,048,575 data rows. Budget disk space for the
workbook and database sort. The existing browser downloads still build
files in memory.

Use the same export helpers for your own queries.

```python
from ionbus_flapi import StreamDownloadResponse, csv_chunks, xlsx_chunks

def export(rows, excel=False):
    header = ["Symbol", "Shares"]
    if excel:
        return StreamDownloadResponse(
            xlsx_chunks(header, rows), "orders.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    return StreamDownloadResponse(
        csv_chunks(header, rows), "orders.csv", "text/csv; charset=utf-8"
    )
```

`csv_chunks` includes a UTF-8 BOM and prefixes formula-like text with an
apostrophe. Numeric values remain numeric. `xlsx_chunks` writes text as
literal strings, including headers. Missing values produce blank cells in
both formats. Excel exports strip unsupported control characters and
convert timezone-aware datetimes to UTC before removing timezone info.
For a custom openpyxl workbook use
`append_xlsx_row(sheet, values)` for each header and data row.
Excel requires openpyxl and finishes building the file before transmitting
the first byte. Allow space for temporary sheet XML and the final workbook.
A killed process can leave temporary files. An interrupted CSV can look
complete. Check the expected count before relying on an export.
On Robyn, disconnecting a client can delay generator cleanup. Avoid
relying on prompt cancellation to release a shared resource.

### Forms

Create interactive forms:

```python
from ionbus_flapi import FormComponent, FormElement

form = FormComponent(
    elements=[
        FormElement(name="username", box=True, label="Username"),
        FormElement(name="role", values=["Admin", "User"]),
        FormElement(name="active", checkbox=True, default=True),
    ],
    submit="Save",
)
```

#### Dependent choices in JavaScript forms

Set `js_suggest_function` to a POST endpoint and `js_suggest_fields` to
the names of the controls that drive the suggestions. Declare an empty
dropdown with `values=[]`. Add `box=True` for a search box that also
accepts free text. Outside a suggestion target, a dropdown with an empty
list keeps its default option.

```python
from ionbus_flapi import (
    FormComponent, FormElement, get_request_context, prepare_route,
    register_api_endpoint,
)

def suggest_options():
    fields = get_request_context().json["formData"]
    choices = {
        "AAPL": ["AAPL 180 Call", "AAPL 190 Put"],
        "MSFT": ["MSFT 410 Call", "MSFT 420 Put"],
    }
    return {"contract": choices.get(fields.get("ticker"), [])}

# Register once during endpoint initialization.
register_api_endpoint("Forms", "suggest", suggest_options, methods=["POST"])

# In the page handler, use your existing save endpoint.
form = FormComponent(
    elements=[
        FormElement(name="ticker", values=["", "AAPL", "MSFT"]),
        FormElement(name="contract", values=[]),
    ],
    js_save_function=prepare_route("Forms", "save"),
    js_suggest_function=prepare_route("Forms", "suggest"),
    js_suggest_fields=["ticker"],
)
```

On page load and whenever a source changes, the form posts only the named
fields, for example `{"formData": {"ticker": "AAPL"}}`. Return a JSON
object keyed by target field name. Each value can be a list of choices
or a mapping from submitted values to display labels. Include every
target in each response. Missing or empty choices clear the list and
disable empty dropdowns. Valid dropdown selections and free text survive
updates. Check the submitted values again in your save handler.

The example server's `Forms/OptionSuggestions` page uses two sources
and two targets to compare a call on one ticker with a put on another.

### API Endpoints

Register JSON API endpoints:

```python
from ionbus_flapi import register_api_endpoint

def my_api() -> dict:
    """Returns user data."""
    return {"users": [...], "count": 10}

register_api_endpoint(MODULE_NAME, "users", my_api, methods="GET")
```

### Request Context

Access request data within endpoints:

```python
from ionbus_flapi import get_request_context

def my_endpoint():
    ctx = get_request_context()
    user = ctx.username
    params = ctx.args
    theme = ctx.theme
    # ...
```

### Local proxy and identity

See [deployment options](deployment/README.md) for Caddy, Nginx,
Compose and separate hosts.

The [two-user walkthrough](examples/README.md#local-caddy-and-two-users)
runs an optional [Caddyfile](deployment/Caddyfile) with a separate backend.
Authentication stays upstream. Use the verified identity for authorization.

```python
from ionbus_flapi import get_request_context

def visible_positions(positions_by_owner):
    owner = get_request_context().authenticated_user
    return positions_by_owner.get(owner, []) if owner else []
```

`authenticated_user` is `None` without a verified user. Avoid relying on
raw headers, browser-supplied user IDs, or the Windows account fallback.
The application decides which rows a user can read or change.

```yaml
host: 127.0.0.1
port: 5051
use_proxy: true
public_url: https://localhost:8443
identity_header: X-Webauth-User
require_identity: true
proxy_secret_file: .flapi-proxy/secret
```

The public URL identifies the external HTTPS origin, without the route
prefix. It supplies the scheme and host used by same-origin POST checks.
Preserve the public Host header. Set the configured identity header from
the authenticated account after removing client aliases. Overwrite
`X-Flapi-Proxy` with the private key from `proxy_secret_file`. A missing
or incorrect key, invalid host, or missing required identity denies access.
With `require_identity: false`, the proxy key and host are still mandatory.
Changing the identity header also requires updating the proxy configuration.
Legacy `use_proxy` configurations without these options retain their
previous forwarded-host checks for `request.user`. These checks do not
establish a verified identity. In this mode `authenticated_user` stays
`None` and the identity examples are hidden. Use stable ASCII identifiers
across backends because header decoding can differ for non-ASCII text.
In verified mode static files require the proxy too. Flapi's Robyn file
handler streams files of 64 KiB or more in 64 KiB chunks. This applies
to verified static requests, static files when listings are enabled and
supporting files under `/markdown/`. This handler does not support range
requests or cache validators. Markdown rendering still reads the full
document on all backends. FastAPI rejects
custom WebSocket connections in this mode until a verified WebSocket
adapter is available.

Keep the backend private and the secret off the public network. A local
process that can read the secret can impersonate the proxy. This development
recipe uses a single machine. Keep confidential data out of static files.
Do not enable a shutdown endpoint for ordinary authenticated users.

Both generated and custom grid preference keys include the verified owner.
Anonymous storage remains separate. The browser stores filters in plaintext.
Clear saved settings before logout on a shared device.

### Cookies

Set cookies for persistence:

```python
from secrets import token_urlsafe
from ionbus_flapi import set_cookie

set_cookie("my_preference", "value")
set_cookie("demo_id", token_urlsafe(32), max_age=None, httponly=True,
           secure=True, samesite="Lax")  # HTTPS
```

`max_age` is in seconds and defaults to ten years. Pass `None` for a
session cookie or zero to clear one. SameSite defaults to Lax. Passing
the string `"None"` requires Secure. HttpOnly excludes JavaScript access.
Cookies are shared across ports on a host. Use separate hosts for services
with different trust levels.

## Themes

Flapi supports three themes: `system`, `light`, and `dark`.

The theme toggle button cycles through themes when clicked. To add it:

```python
FlapiPage(title="My Page", objects=[...], theme_toggle=True)
```

### Homepage description

Set `index_body` in the server YAML to display a short introduction above
the endpoint list. Flapi inserts this field as trusted HTML. Markdown
syntax in the field is displayed literally. Link to a rendered Markdown
file for longer documentation.

```yaml
proxy_prefix: My_App
title: "Reports on {backend}"
index_body: |
  <h2>Hello {username}!</h2>
  <p>Browse daily reports or read the
  <a href="/My_App/markdown/docs/README.md">report guide</a>.</p>
```

`{backend}` in `title` or `index_body` displays FastAPI, Flask or Robyn.
In Python, call `get_app_name()` after initialization. The existing
`{app_name}` in `title` uses the URL prefix, falling back to `app_type`.

In `index_body`, `{username}` inserts the HTML-escaped, verified proxy
identity as text. For example, the heading reads **Hello cplager!** when
that user is signed in. Without a verified identity Flapi removes the token
and one preceding space, leaving **Hello!**. Omit the heading to skip
the greeting. Use the token in HTML text only.

Example servers automatically link to `static/docs/README.md` when it
exists and Markdown hosting is enabled.

### Serving Markdown and browsing static files

These independent YAML settings work with FastAPI, Flask and Robyn.
The defaults are

```yaml
serve_markdown: true
static_directory_listing: false
```

Flapi registers the routes at startup. No call to
`register_markdown_endpoint()` is needed. Restart to change the settings.
Prefix each URL below with the configured `proxy_prefix`, if any.

| URL | Result |
| --- | --- |
| `/static/docs/README.md` | Original Markdown file |
| `/markdown/docs/README.md` | Rendered document with theme controls |
| `/markdown/docs/` | Rendered `README.md`, or 404 when absent |
| `/markdown/docs/chart.png` | Same image as `/static/docs/chart.png` |
| `/static/docs/` | Directory index only when listing is enabled |

Keep documents and supporting files together under `static/`. For example,
in `static/docs/README.md`, use `[Details](details.md)` and
`![Chart](chart.png)`. Refresh after editing. The original
`/markdown?filename=docs/README.md` URL redirects to the document.
Setting `serve_markdown: false` disables both Markdown URL forms.

Only render trusted documents. Markdown permits embedded HTML. Enabling
directory listings exposes file and folder names throughout the static
tree. Dot-prefixed entries are omitted from indexes. Anyone with access
to a file URL can still request it when listing is off. Keep private files
outside the static directory.

### Markdown

`MarkdownComponent` follows the page theme. System mode responds to OS theme
changes. GitHub-style headings, links, tables, quotes and code blocks are
scoped to Markdown. Use trusted content since Markdown can include raw HTML.

```python
from ionbus_flapi import FlapiPage, MarkdownComponent

def report():
    return FlapiPage(
        "Positions",
        [MarkdownComponent(text="## Portfolio\n\n**Value** $31,900")],
        theme_toggle=True,
    )
```

Use `MarkdownComponent(filename="reports/positions.md")` for a document
under `static/reports/`. Put relative images alongside the document.
See [the complete example](examples/Layout/endpoints.py).

## Directory Structure

Recommended project structure:

```
my_project/
├── app.py
├── config/
│   ├── windows.yaml
│   └── linux.yaml
├── static/
│   ├── base.css
│   ├── themes/
│   │   ├── system.css
│   │   ├── light.css
│   │   └── dark.css
│   └── assets/
├── sampleData/
└── MyEndpoints/
    ├── __init__.py
    └── endpoints.py
```

## Dash Integration

For experimental Dash support on Robyn, run
`python -m pip install ".[robyn,dash]"` from this checkout. Use
`app_type: robyn` and register Dash endpoints as shown below. The
example server automatically registers its Dash demo when available.

Robyn passes requests to Dash's Flask WSGI app in the same process.
Only Robyn listens for connections. No Flask app or Dash workers are
created until the first Dash endpoint is registered.

Dash gets a separate pool with `max_threads` workers and the same number
of pending slots. Excess requests return HTTP 503. Responses are buffered
in memory, so avoid large downloads and streaming responses. Multipart
requests on Dash routes return HTTP 415. Standard JSON callbacks and
base64 uploads use the normal Dash protocol. With `use_proxy` enabled,
direct Dash routes use the same proxy check as Flapi pages on all three
backends.

For a Dash app beside the wrapper page, use `DashComponent("chart")`.
To specify a path from the site root, include the public prefix, as in
`DashComponent("/Example_Flapi/Dash/chart/")`. Both forms work with or
without a trailing slash on the wrapper URL.

**Upgrading existing iframes?** Pass raw query values, for example
`DashComponent("chart", sector="Oil & Gas")`. Remove any earlier manual
percent-encoding to avoid encoding the same value twice.

Embed interactive Dash apps within Flapi pages:

```python
from ionbus_flapi import register_dash_endpoint, DashComponent, FlapiPage
from dash import dcc, html

def initialize():
    # Register a standalone Dash app
    dash_app = register_dash_endpoint(
        MODULE_NAME,
        "my_dash_app",
        ep_description="Interactive Dash application",
        show_in_dir=True,
    )

    # Configure Dash layout
    dash_app.layout = html.Div([
        dcc.Dropdown(id="dropdown", options=[...]),
        dcc.Graph(id="graph"),
    ])

    # Add callbacks
    @dash_app.callback(...)
    def update_graph(...):
        ...

def my_page() -> FlapiPage:
    # Embed Dash app in a FlapiPage
    return FlapiPage(
        title="Page with Dash",
        objects=[
            DashComponent("my_dash_app", height="600px"),
        ],
    )
```

## Background reports

Create one `JobStore` per application and register its shutdown handler.
Use a stable authenticated owner on every request for private data.
The [report example](examples/README.md#background-reports) uses isolated
anonymous sessions for simulated data.

```python
from ionbus_flapi import JobStore, register_shutdown_callback

store = JobStore(workers=2, capacity=100, ttl=600, per_owner=10)
register_shutdown_callback(store.shutdown)

def run(progress):
    progress(50, "Summarizing")
    return b"report data"

def submit(owner):
    return store.submit(owner, run)

def lookup(owner, job_id):
    return store.get(owner, job_id)
```

Call `submit` from a protected POST. Capture validated parameters before
leaving the request. Workers receive a callback taking an integer percent
and message. Return a small result or a reference. Keep the result private
until the download handler checks ownership. `get` returns a `Job` with
`id`, `state`, `percent`, `message` and `result`, or `None` for missing,
expired or inaccessible IDs. States are `queued`, `running`, `complete`
and `failed`. Raise `JobError` only with a message safe for the owner.
Other ordinary exceptions are logged and shown as “Job failed”.

Capacity and the optional `per_owner` limit include retained results.
Full or shutting-down stores raise `JobUnavailable`, a `RuntimeError` subclass.
The lifetime in seconds starts at completion or failure. Lookup and
submission remove expired entries. Shutdown cancels queued work. Running jobs
should call `progress` regularly and let its shutdown exception propagate.
Shutdown still waits for work that blocks or never calls back.
Jobs live in one process. Multi-worker hosting and recovery after restart
require a shared job backend.

## Module workers

Call `module_workers()` inside the initializer passed to
`register_endpoint_group`. Flapi gets the prefix from the registered group.
Keep the returned handle if an endpoint needs to look up or stop work later.

```python
from ionbus_flapi import module_workers, register_endpoint_group

def refresh():
    print("Refresh daily data")

def initialize():
    workers = module_workers()
    workers.periodic("daily_data", refresh, 300)

register_endpoint_group(initialize, "Equities")
register_endpoint_group(initialize, "Futures")
```

These start immediately as `Equities.daily_data` and `Futures.daily_data`.
By default each waits 300 seconds after completing its previous run.
Use `schedule="fixed_rate"` to keep a steady cadence and skip missed ticks.
Use `workers.get("daily_data")` to inspect the handle or
`workers.stop("daily_data")` to stop just that group's worker.

For one call use `workers.register("load", refresh)`. For a dedicated queue
use `queue = workers.scheduler("maintenance")` and
`queue.call_later(60, refresh)`. Callbacks on one queue run serially.
Choose unique local names without dots across the three methods.
Stopped names remain reserved in the process-wide ThreadManager.
See [LiveData](examples/LiveData/endpoints.py) for periodic publishers.

## Data initialization

Pass a zero-argument function as `initialize_data=` to
`register_endpoint_group`. Flapi registers routes once, then calls the
function synchronously before returning from registration. Disabled groups
skip both calls. For groups using this option, an exception in either startup
step propagates so the server cannot silently start with missing data.

```python
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ionbus_flapi import register_endpoint_group

zone = ZoneInfo("America/New_York")

def initialize_data():
    load_and_publish_positions()  # Your application code
    now = datetime.now(zone)
    five = now.replace(hour=5, minute=0, second=0, microsecond=0)
    return five if now < five else five + timedelta(days=1)

register_endpoint_group(initialize, "Equities", initialize_data=initialize_data)
```

| Return value | What Flapi does |
| --- | --- |
| `None` | Stop scheduling. A first return of `None` creates no timer. |
| A future datetime | Call the same function once at that time. |
| Now or a past datetime | Queue the next call immediately in the background. |

Each return schedules at most one successor on the dedicated
`Equities.initialize_data` queue. Use a different local name for your own
workers. Calls for one group cannot overlap. Different groups can refresh
concurrently. The first datetime establishes whether the queue expects
aware or naive datetimes. Keep that choice consistent. A shutdown request
cancels pending work and prevents an active callback from rearming.

Choose when to retry in your application. An uncaught background error is
logged and stops this callback chain. If you have usable data, keep it and
return a future retry time. Repeatedly returning an overdue timestamp will
run continuously. See the [daily example](examples/README.md#daily-positions)
for a single immediate catch-up, retry delays and atomic file replacement.

When a recurring chain stops unexpectedly, the log names the group.
For a registered timer, inspect `ThreadManager.get("Equities.initialize_data").status`
from `ionbus_utils.threading_utils` for failures and the last error.
A startup callback that returns `None` creates no timer. A cold load runs
before the server binds its port and installs its normal shutdown handlers.
During background work check `is_shutting_down()` between expensive stages
and return `None` to leave completed checkpoints available for the next run.

## Server Shutdown

Run `ionbus_flapi.serve()` on the main thread. Flask (Waitress), FastAPI
(Uvicorn) and single-process Robyn use one shutdown path for Ctrl+C,
SIGTERM and the configured HTTP endpoint. A valid HTTP response acknowledges
the request. Cleanup may still be in progress.

Flapi sets the shutdown event, requests cooperative cancellation of **all**
workers in the process-wide ionbus_utils ThreadManager, runs cleanup callbacks
once in registration order, then waits for workers to finish. A callback
can unblock pending I/O. Join a worker before closing a resource it still
uses. Exceptions in one cleanup callback are logged and the next callback
still runs. Open Flapi event streams stop producing data.

Use one server lifecycle per process. Restart in a fresh process. Set the
hard deadline in the supervisor, for example `podman stop --time 30`.
A responsive process can exit immediately. A stuck callback or worker
can otherwise hold shutdown open indefinitely.

### Config

Add `shutdown_code` to your YAML config:

```yaml
app_type: fastapi
port: 5080
proxy_prefix: MyApp
shutdown_code: "my_secret_code"  # Required to enable shutdown endpoint
```

### Shutdown Endpoint

Once configured, access `/MyApp/shutdown?code=my_secret_code` to shut down the
server.

### Shutdown Callbacks

Register functions to run before shutdown (cleanup resources, save state, etc.):

```python
from ionbus_flapi import register_shutdown_callback

def cleanup_resources():
    """Called when server shuts down."""
    print("Cleaning up...")
    # Close database connections, save state, etc.

# Register during initialization
register_shutdown_callback(cleanup_resources)
```

## Real-Time Data Streaming

Use `EventStreamManager` for Server-Sent Events (SSE) to push live data updates:

```python
from datetime import datetime

from ionbus_flapi import (
    EventStreamManager, EventStreamTypes, FlapiPage, HtmlComponent,
    get_flapi, module_workers, register_endpoint, register_endpoint_group,
)

clock = EventStreamManager("Clock", modes=EventStreamTypes.DIV)

def live_page():
    return FlapiPage(
        title="Server clock",
        stream=(clock, "seconds"),
        objects=[HtmlComponent(html='<div id="time">Waiting...</div>')],
    )

def publish_time():
    if clock.has_subscriptions():
        clock.broadcast_event("seconds", {
            "MessageType": "div",
            "DivId": "time",
            "Html": datetime.now().strftime("%H:%M:%S"),
        })

def initialize():
    clock.register(get_flapi())
    register_endpoint("Clocks", "clock", live_page, ep_description="Server clock")
    module_workers().periodic("publish", publish_time, 1)

register_endpoint_group(initialize, "Clocks")
```

Register the group after `ionbus_flapi.initialize()` and before `serve()`.
Open `Clocks/clock` under the configured URL prefix. The page
subscribes to `seconds`, the same channel used in `broadcast_event`.
Flapi adds the EventSource and pause button. Use trusted HTML for `DIV`
updates. Escape any user-supplied text before inserting it.

### Pause and resume

With `include_pause=True` (the default), **Pause** freezes the display.
The browser keeps receiving events on the same connection. **Resume**
replays them in arrival order, including intermediate values, grid deletes
and chart points with their original timestamps. New events queue behind
the backlog. You can pause again during catch-up.

Replay runs in short batches. A number may change several times between
browser paints. Charts still honor `MaxPoints` and `MaxWidth`.
Each tab buffers up to `max_pending` events, including new messages
arriving during catch-up. If the next message would overflow the queue,
the display freezes and asks for a reload. Closing the tab loses the queue.

### Synchronized dashboard updates

To pause between complete ticks, group related messages in one SSE event.

```python
manager.broadcast_event("dashboard", {
    "MessageType": "batch",
    "Messages": [totals_update, tree_update, plot_update],
})
```

Use a nonempty list of ordinary update messages. Enable their individual
types on the manager. A batch consumes one sequence number and one
queue slot. The browser finishes an in-progress batch before pausing and
waits for each plot update before moving on. Passing a list directly to
`broadcast_event` still sends separate events.

Grouping controls playback. It provides no rollback if a later component
fails. Use a verified grid or a strict disconnect policy to freeze on
errors. Under Continue on an unverified page, a thrown error skips
the remaining messages in that batch. Earlier changes stay visible and
components may disagree until refreshed. See the [portfolio walkthrough](examples/README.md#live-portfolio-dashboard).

### Live feed reliability

Grid hosts have a 1px minimum height so an empty grid can start with
automatic sizing. If either dimension is zero, Flapi waits for layout
using ResizeObserver. Each grid initializes independently, once. The
page opens its event stream after all grids of the enabled stream types
are ready. A hidden grid of an enabled type can therefore delay the feed
until its tab opens. A live setup error shows a reload control. A
JavaScript form that reads grid rows through `jqx_grid_names` asks the
user to reveal an uninitialized grid before submitting.

By default the server subscribes when it renders the page. This preserves
deltas while the browser loads. A long wait can exhaust the queue or
expire the subscription, requiring a reload for incremental feeds.

For periodic **full snapshots** like the Level 2 book, use the following manager.

```python
book = EventStreamManager(
    "L2Book",
    modes=EventStreamTypes.GRID | EventStreamTypes.DIV,
    snapshot_feed=True,
)
```

Every data event must cover **every streaming target on the page**.
Flapi cannot detect a missing target. A separate timestamp event could
mark the page current while the book still shows old data. Send updates
in one `batch`, like the book and its timestamp in
[LiveData](examples/LiveData/endpoints.py). Grid and tree messages
replace all rows, including removal of omitted rows. Use an empty
`Rows` list to clear a grid. Send tree parents before children.

For flat grids, supply a stable, unique `UpdateId` column in every
snapshot. Flapi follows selected rows and cells by that key, dropping
selections when their records disappear. It preserves sort, filters,
scroll position and client-side paging where the new result permits.
Each full refresh processes the entire row set, so consider incremental
updates for large, fast-changing grids.

A `PagedFrameComponent` fetches a single page from its own endpoint.
It can share a page with live components. Sending it a grid event
raises an update error and leaves its local page untouched.

Snapshot feeds subscribe when the browser connects. On reconnection,
Flapi uses `Last-Event-ID` to resume a live subscription for the same
tickers. After a sequence gap or stream restart the next snapshot
restores the display. A heartbeat alone cannot do that. Explicit
disconnect policies and queue limits still apply. Pause replays all
received updates in order, including those buffered before a reconnect.

Leave `snapshot_feed=False` for deltas. Flapi rejects snapshot mode for
append-only plots and for verified or collaborative grids, which rely
on continuous revision history.

FlapiPage shows status below the title even with `include_pause=False`.
Custom pages can use `esm.javascript(address)` without `esm.html()`.
Include the controls to show warnings and offer manual reload.
The default settings are shown below.

```python
clock = EventStreamManager(
    "Clock",
    modes=EventStreamTypes.DIV,
    on_disconnect="continue",
    stale_after=10,
    reconnect_grace=None,
    max_pending=10_000,
)
```

An idle connection sends a named SSE heartbeat about once a second.
The browser reports a stale connection after `stale_after` seconds without
a message or heartbeat. Set this timeout above one second. Heartbeats
measure the connection to Flapi. They cannot tell whether a publisher
stopped sending fresh prices.

| `on_disconnect` | On connection loss or timeout |
|---|---|
| `"continue"` | Reconnect and clear the connection warning once a heartbeat or update proves continuity. |
| `"freeze"` | Close the stream and show a Reload button. |
| `"reload"` | Attempt one automatic reload per tab and URL. Detected edits or unavailable session storage block it. The guard resets after 60 seconds of healthy delivery or an explicit Reload. |

Use `"freeze"` for pages with custom editors or unsaved application state.
The reload guard observes input, change and grid edit events. It cannot
detect changes made only in application code.

The page shows disconnections immediately. `reconnect_grace` controls how
many seconds to wait for the same stream ID and a consecutive event or
matching heartbeat. Opening a socket alone never extends the deadline.
By default, verified pages wait `stale_after` seconds and other pages
apply their policy immediately. Set zero for immediate handling.

All pages ignore duplicate deliveries and stop on queue overflow.
Incremental feeds also stop on a new stream ID or sequence gap.
On ordinary Continue pages, an update
that fails during display or replay is logged and skipped. A persistent
warning remains until reload. Verified pages and the stricter policies
stop on application errors. Reload requests a fresh initial page and
cannot reconstruct missing history.

`broadcast_event` validates and encodes the full batch before queuing it.
Nonfinite numbers and unsupported types raise in the publisher without
consuming sequence numbers. Use `frame_records` for pandas missing values
and timestamps. A sequence check cannot detect an update omitted by the
publisher.

#### Several live tabs

Each live page uses one long-lived EventSource connection. Over HTTP/1.1,
browsers commonly limit connections to six across tabs on the same origin.
Additional streams and ordinary page requests can wait for a free slot.
Use HTTPS with HTTP/2 on the browser-facing side of Caddy or Nginx for
many live tabs. The proxy can still use HTTP/1.1 upstream. Disable response
buffering for streaming routes and size backend workers for concurrent
streams. See [MDN on EventSource limits](https://developer.mozilla.org/en-US/docs/Web/API/EventSource).

### Optional live table verification

A sequence number detects missing messages. A checksum can also catch
incorrect values when every message arrived. See the
[verified P&L example](examples/LiveData/verified_pnl.py) and
[walkthrough](examples/README.md#verified-pl).

Start with a complete, read-only flat grid. Give each row a stable unique
string or integer key. Set `verify_key` and the initial `revision` on the
grid. Flapi checks the initial snapshot automatically. Render the page
while holding the same lock used to change and publish the table, because
`str(page)` opens the subscription.

```python
from ionbus_flapi import (
    FlapiPage, FrameComponent, FrameVerification, frame_checksum, frame_records,
)

# Once per published table. Use either threshold or both.
checks = FrameVerification(every_seconds=10, every_updates=100)

def positions_page():
    with lock:
        grid = FrameComponent(
            positions, name="Positions", verify_key="Symbol", revision=revision,
        )
        return str(FlapiPage(
            title="Positions", objects=[grid], stream=(manager, "positions"),
        ))
```

Use a manager with `EventStreamTypes.GRID`. After applying each batch
under the publisher lock, increment the table revision once and send
complete replacement rows for the changed keys. Use only the columns
sent to this grid when computing its checksum.

```python
update = {
    "MessageType": "grid",
    "GridName": "Positions",
    "UpdateId": "Symbol",
    "Revision": revision,
    "Rows": frame_records(changed_rows),
}
if checks.due():
    update.update(frame_checksum(positions, key="Symbol"))
manager.broadcast_event("positions", update)
```

The first threshold reached resets both counters. The helper runs only
when called. For an idle check, call `checks.due(idle=True)` from your
publisher and send a message without advancing the revision.

```python
if checks.due(idle=True):
    manager.broadcast_event("positions", {
        "MessageType": "verify", "GridName": "Positions", "Revision": revision,
        **frame_checksum(positions, key="Symbol"),
    })
```

Checks run in replay order and cover every underlying row, even when
filtered out. A gap in table revisions or a mismatch stops the stream.
Verified pages require a stable, explicit string grid name matching
`GridName`. After a brief interruption the next checkpoint confirms the
table. If the reconnect deadline expires, even Continue freezes a verified
page. The status shows the last successful check. Reload for a fresh snapshot.

Use unique string column names and JSON scalar values. `frame_records`
converts missing values to null and datetimes to UTC ISO strings (naive
datetimes assume UTC). Keep numbers finite and within ±(2⁵³ − 1). Use
integer cents for money. The synchronous CRC32 checksum detects accidental
data divergence. It cannot authenticate data or detect display-only errors.

### EventStreamTypes

See the [live plots](examples/README.md#live-plots) and
[live tree grid](examples/README.md#live-tree-grid) for sample messages.
Set `MaxPoints` on a plot message to bound the number of points retained
per updated trace. `MaxWidth` controls the visible time window.

| Type | Description |
|------|-------------|
| `GRID` | Update JQX Grid rows |
| `TREE_GRID` | Update cells by key or replace the tree with a snapshot |
| `DIV` | Update div innerHTML |
| `LINE_PLOT` | Extend Plotly line chart |
| `OHLC_PLOT` | Extend Plotly OHLC chart |

Combine types with `|`: `EventStreamTypes.GRID | EventStreamTypes.DIV`

### Dynamic trees

Set `treegrid_expand=2` on a tree `FrameComponent` to open the first two
levels of parents when the grid is first bound. The default `0` leaves
branches collapsed. A depth beyond the last level opens the entire tree.
Later snapshots preserve expansion and collapse choices for surviving IDs.
New parents start collapsed. The older `expand_column` and `expand_tier`
options do not control tree expansion.

For ordinary `tree_grid` updates, missing keys are skipped. For structural
changes send a complete snapshot including parent totals calculated from
the same data. Given a tree named `Holdings` with `treegrid_key="id"` and
`treegrid_parent="parent"`, a snapshot can look like this.

```python
message = {
    "MessageType": "tree_grid", "GridName": "Holdings",
    "UpdateId": "id", "Snapshot": True,
    "Rows": [
        {"id": "Income", "parent": "", "Holding": "Income", "Value": 100},
        {"id": "Lot42", "parent": "Income", "Holding": "AAPL", "Value": 100},
    ],
}
```

List parents before children. Use unique stable keys. New keys insert
rows, a changed parent moves a row, and omitted keys delete rows. An
empty list clears the tree. Rebinding restores expansion and selection
for surviving keys. A removed row stays unselected if it later returns.
Use consistently typed string or safe integer keys. Parent references
must match the key type. Use cell updates between structural changes to
reduce traffic. Publish full snapshots periodically or on subscription
to repair missed changes in continue mode. Choose `on_disconnect="reload"`
when stale structure is unacceptable.

Each snapshot rebinds the entire tree. Pausing retains every received
snapshot and replay applies them in order. The queue limit counts messages,
so budget for the full size of every snapshot and tune `max_pending`
for your tree. Test rendering cost before increasing frequency.
Try [Live account transfers](examples/README.md#dynamic-tree).

## URL Utilities

### extract_variables_from_address

Parse query parameters from URL strings (useful in Dash callbacks):

```python
from ionbus_flapi import extract_variables_from_address

url = "/MyApp/page?foo=bar&baz=123"
params = extract_variables_from_address(url)
# {'foo': 'bar', 'baz': '123'}
```

## Setup Script

### Run the full example server

The [recommended installation](INSTALL.md#recommended-installation) includes
Matplotlib for the example plots and openpyxl for the Excel report.
Flapi already gets PyArrow through `ionbus-utils` for reading Parquet files.
Choose a new directory for the examples.

```bash
python -m ionbus_flapi.setup_project my_demo --example
cd my_demo
python app.py config/local.yaml
```

Open [the local example directory](http://127.0.0.1:5080/Example_Flapi/).
Every installation includes the [example sources](examples/README.md) and
sample data. Locate them without starting a server with

```bash
python -c "from ionbus_flapi import examples; print(examples.__path__[0])"
```

The `--example` command copies the bundled app, seven endpoint groups and
sample data into a new directory. It creates styles and icons offline.
The browser needs internet access to load libraries from CDNs by default.
To host the libraries locally, run the following from the project directory
and restart the server.

```bash
python -m ionbus_flapi.download_javascript
```

This downloads the latest versions from npm. To create the project
and install the latest versions in one command, use
`python -m ionbus_flapi.setup_project my_demo --example --local-assets`.
If the download fails, the project remains usable and you can retry the
asset command separately. Git and Node.js are unnecessary.

Use `--port 8080` or `--prefix Demo` to customize the local URL.
The example index displays the running Flapi version. Each section heading
links to its `endpoints.py` on GitHub. The numbered link opens the original release
and `main` opens the latest code.
Local edits do not appear on GitHub. In Python, use `ionbus_flapi.__version__`
for the installed version and `ionbus_flapi.get_flapi_tag()` for the release
tag. In a Git checkout the helper uses the nearest release tag reachable
from the current commit, even if the checkout includes newer changes.
Groups added since that tag show only the link to `main`.
It returns `None` if no release tag is available locally.

### Update a copied example server

Upgrading Flapi leaves existing copies alone. From the parent directory,
preview changes using the installed package, then apply them offline.

```bash
python -m ionbus_flapi.setup_project my_demo --update-examples --dry-run
python -m ionbus_flapi.setup_project my_demo --update-examples
```

Every update requires a valid `.flapi-examples.json`, including forced
updates. It stores each file’s release and SHA-256 checksum. Text comparisons
ignore CRLF versus LF. If the manifest is missing or damaged, restore it
from backup or create a fresh copy with `--example`. The server can still
run without numbered source links.

A normal update adds new files and replaces unchanged originals. It
preserves edits, deletions and local files that collide with new examples.
If a group mixes preserved and updated Python files, check the imports
before restarting. A helper may have changed its interface.

**Force overwrites edits and restores missing files.** Back up anything
you want to keep. Specify one or more project-relative files or groups to
limit the entire update to those paths. Preview first, then remove
`--dry-run` to apply.

```bash
python -m ionbus_flapi.setup_project my_demo --update-examples --force Grids/paged.py --dry-run
python -m ionbus_flapi.setup_project my_demo --update-examples --force Grids Forms/endpoints.py --dry-run
```

With no paths, `--force` covers every bundled example file, including
`app.py`, the README, sample data, bundled Markdown guides under
`static/docs/` and `static/images/ionbus_flapi.png`.

```bash
python -m ionbus_flapi.setup_project my_demo --update-examples --force --dry-run
python -m ionbus_flapi.setup_project my_demo --update-examples --force
```

Updates skip identical files and leave retired files, configuration,
other static assets and unrelated files alone. Refreshed README links use the
port and prefix in `config/local.yaml`. A read-only file that needs replacing
blocks the update until you make it writable. Linked development projects
cannot be refreshed this way.

### Link examples for development

Both linking commands require Git and an `ionbus_flapi` Git submodule.
Run them from the parent checkout so Python imports the submodule.
Standalone clones and ordinary package installations cannot create links.

```bash
python -m ionbus_flapi.setup_project dev_demo --example --link
```

The launcher, config and static assets belong to the new project.
**Edits to linked endpoint groups and sampleData change the submodule.**
Use plain `--example` for an independent copy from any installation.

To link just the groups and data into an existing directory, run
`python -m ionbus_flapi.link_examples dev_demo`. The directory defaults
to the current working directory. This command reuses correct links,
refuses to overwrite local files and does not download browser libraries.
Windows tries native symlinks first and falls back to directory junctions.
macOS and Linux use symlinks.

### Create an empty server

```bash
python -m ionbus_flapi.setup_project my_app --empty
cd my_app
python app.py config/local.yaml
```

The generated `app.py` initializes Flapi and registers the `Main` group.
Open [Hello](http://127.0.0.1:5080/My_App/Main/Hello) and edit `hello()`
in `Main/endpoints.py`. Register additional pages in that module's
`initialize()` function. Set the URL prefix and port with
`--prefix` and `--port` when creating the project, or edit the YAML later.
Use `--local-assets` to download the browser libraries during setup.

### Create a starter project

Use the setup script to create a new project:

```bash
python -m ionbus_flapi.setup_project my_new_project
```

With neither `--empty` nor `--example`, the starter includes a `Sample`
endpoint group and separate Windows and Linux configuration files.

### Host the browser libraries locally

Set `asset_source` in the YAML file passed to `app.py`. The setting
controls Flapi's browser libraries. The Python server runs in the same
place with either source.

| `asset_source` | What happens at startup |
|---|---|
| `auto` (default) | Use local jQuery, jqWidgets and Plotly when all three are complete. Otherwise use CDNs for all three. |
| `local` | Require a complete local set. Missing files stop startup with a repair command. |
| `cdn` | Use web-hosted libraries even if local copies exist. Skip local discovery and ignore `asset_versions`. |

Startup logs the selected source and local versions. It never downloads
libraries. CDN pages need internet access in the browser. For an offline
deployment, download the libraries first and set `asset_source: local`
to prevent a fallback. In `auto` mode any nonempty `asset_versions`
mapping also requires a complete local set.

Add `--local-assets` to either quick start to download the libraries
during setup. The generated configuration stays on `auto`.

```bash
python -m ionbus_flapi.setup_project my_app --empty --local-assets
python -m ionbus_flapi.setup_project my_demo --example --local-assets
```

For an existing Flask, FastAPI or Robyn project, run this from the project
root and restart the server.

```bash
python -m ionbus_flapi.download_javascript
```

Setup needs internet access once. It uses Python to fetch the latest
jQuery, jquery-ui-dist, jqwidgets-scripts and plotly.js-dist-min releases
from the npm registry and checks their SHA-512 digests. Node.js and npm
are unnecessary. Flapi serves jQuery, Plotly and jqWidgets from the project.
The downloader includes jqWidgets. Review the
[jqWidgets license](https://jqwidgets.com/license/) before using it in a
commercial project.
Flapi does not load jQuery UI automatically. Startup skips it if no
complete version is installed, unless you explicitly request `jquery-ui`
in `asset_versions` (including `latest`).
Custom HTML and third-party components can still refer to external services.

Our December 24, 2026 download retrieved jQuery 4.1.0, jQuery UI 1.13.3,
jqWidgets 27.2.1 and Plotly.js 4.4.0. Each run requests the latest npm
release for every library whose version you omit.

The command fills in missing styles and icons without replacing custom
files. Rerun setup to check npm for updates. Each library lives under
`static/flapi-assets/<library>/<version>/`. Existing versions stay in place.
For example, install a second combination alongside the latest releases.

```bash
python -m ionbus_flapi.download_javascript --jquery 3.6.0 --jquery-ui 1.12.1 --jqwidgets 17.0.0 --plotly 3.3.1
```

For local discovery Flapi scans the folders once at startup and chooses the highest
complete version of each library, comparing version numbers numerically.
It makes no network requests. Restart after adding a version. Installing
an older version alone does not downgrade the app.

Use `asset_versions` in the server YAML to select specific releases.
Omitted libraries and `latest` both select the newest installed version.
A missing pin fails startup and lists the versions available locally.
An existing server keeps its configuration if a new pin fails validation.
The Plotly.js download is independent of the Python `plotly` version.

```yaml
asset_versions:
  jquery: "3.6.0"
  jquery-ui: "1.12.1"
  jqwidgets: "17.0.0"
  plotly: latest
```

Deploy the version folders you need with your static files. Setup records
the newest installed versions in `static/flapi-assets/versions.json` for
reference. Editing this file does not change startup selection.
For custom pages, `prepare_asset_url("jquery-ui", "jquery-ui.min.js")`
returns the versioned URL with the application's proxy prefix.

Pin versions you have tested together. Flapi selects each library
independently, so test the combination when upgrading.

The jqWidgets CDN URL is unversioned. Use local version pins for
reproducible deployments. When `asset_source` is absent, Flapi also
recognizes the old `static/jqwidgets` and `static/plotly` directories
even if no asset settings are present.

Older YAML files that specify `local_assets`, `jqx_local`, `plotly_local`
or `plotly_version` keep their previous behavior until you set
`asset_source`. An explicit `asset_source` overrides all four settings.
When migrating, remove the old keys and keep any local version pins
under `asset_versions`.

## Maintainer releases

Use Python 3.11+ and [IonBus Build 1.1+](https://github.com/ionbus/ionbus_build/blob/main/README_RELEASE.md).
Install the release tools with
`conda install -c conda-forge -c ionbus ionbus-build-release`.
Maintain dependencies, package files and Conda settings in
`pyproject.toml`. IonBus Build generates the recipe and `_version.py`.

Run the tests and commit your changes. From the repository root, preview
the files, recipe and release plan.

```bash
ionbus-build check --files
ionbus-build show-recipe
ionbus-build release all --tag --push --dry-run
```

When ready, `ionbus-build release all --tag --push` pushes the branch,
publishes to Conda and PyPI, then pushes the release tag.

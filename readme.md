# Flapi - FastAPI Low-Code Framework

Flapi is a low-code framework for building web applications that serve both
human-facing webpages and JSON APIs. It supports Flask, FastAPI and experimental Robyn backends.

## Installation

**`all` means Flask, FastAPI and Dash on both pip and Conda.** Robyn is
an optional third backend. Use `ionbus-flapi[all,robyn]` with pip for all
three servers and Dash. See [why Robyn is separate](#why-robyn-is-separate)
for platform-specific commands.

**Upgrading?** The base package now installs only shared dependencies.
Update your environment files before recreating an environment. For the
previous set of servers and Dash, replace `ionbus-flapi` with
`ionbus-flapi-all` for Conda or Pixi, or `ionbus-flapi[all]` for pip.
Existing environments may still have previously installed servers.

Choose one package. Each backend package installs the matching Flapi core
and its server dependencies automatically. Set `app_type` in YAML to select
the server at startup. It defaults to `flask`. The core package can use
servers you installed separately. Before calling `initialize()`, install
the selected server and its dependencies.

| YAML `app_type` | Conda or Pixi package | pip package | Included servers and integrations |
| --- | --- | --- | --- |
| — (no server included) | `ionbus-flapi` | `ionbus-flapi` | Shared dependencies only |
| `flask` | `ionbus-flapi-flask` | `ionbus-flapi[flask]` | Flask and Waitress |
| `flask` | `ionbus-flapi-flask-dash` | `ionbus-flapi[flask,dash]` | Flask, Waitress and Dash |
| `fastapi` | `ionbus-flapi-fastapi` | `ionbus-flapi[fastapi]` | FastAPI, Uvicorn and python-multipart |
| `fastapi` with Dash | `ionbus-flapi-all` | `ionbus-flapi[fastapi-dash]` | FastAPI, Uvicorn, python-multipart, Dash, Flask and a2wsgi |
| `robyn` (experimental) | `ionbus-flapi-robyn` where available | `ionbus-flapi[robyn]` | Robyn 0.88.x |
| `robyn` with Dash (experimental) | `ionbus-flapi-robyn` plus `dash` where available | `ionbus-flapi[robyn,dash]` | Robyn, Dash and Flask |
| `flask` or `fastapi` | `ionbus-flapi-all` | `ionbus-flapi[all]` | Flask, FastAPI, Dash and a2wsgi |
| Any of the three | `ionbus-flapi-all` plus `ionbus-flapi-robyn` where available | `ionbus-flapi[all,robyn]` | Flask, FastAPI, Robyn, Dash and a2wsgi |

For example, to run with `app_type: fastapi`, choose one command below.
For Pixi, configure the `ionbus` and `conda-forge` channels in your workspace.

```bash
pixi add ionbus::ionbus-flapi-fastapi
conda install -c ionbus -c conda-forge ionbus-flapi-fastapi
pip install "ionbus-flapi[fastapi]"
```

### Why Robyn is separate

The `all` bundle preserves the original Flask, FastAPI and Dash installation.
Both package managers give it the same meaning so you can move an environment
between pip and Conda without changing which servers it includes.

Robyn requires a compiled binary for the target OS, CPU and Python version.
The Flapi Conda metapackage is architecture-independent, but its Robyn
dependency is platform-specific. For example, on Apple Silicon with Python
3.12, PyPI supplies a Robyn 0.88 wheel and conda-forge has no matching
build. Making Robyn mandatory would prevent Conda from installing `all`
there, even for applications that use only Flask or FastAPI. Native Windows
ARM64 also has [binary availability gaps](dev/arm64.md). Keeping Robyn
optional avoids forcing a source build or emulation on existing users.

#### Install all three servers and Dash

Choose one of the following methods. Installing several backends still
starts only the one selected by `app_type` in YAML.

**pip** on a platform with compatible wheels

```sh
python -m pip install --only-binary=:all: "ionbus-flapi[all,robyn]"
```

For a local checkout before publication, run
`python -m pip install ".[all,robyn]"` from the framework directory.
For Robyn alone use `.[robyn]`.

**Conda or Pixi** on Windows x64, Linux x64 or Intel macOS

The package checks used Python 3.12. Other Python versions can work
when conda-forge provides a matching Robyn 0.88 build.

```sh
conda install -c ionbus -c conda-forge ionbus-flapi-all ionbus-flapi-robyn
```

```sh
pixi add ionbus::ionbus-flapi-all ionbus::ionbus-flapi-robyn
```

**Apple Silicon with Pixi** using the PyPI wheel for Robyn

```sh
pixi add ionbus::ionbus-flapi-all "uvloop=0.22.1"
pixi add --pypi "robyn>=0.88.0,<0.89"
```

The uvloop pin keeps the Conda and PyPI requirements compatible with
Robyn 0.88.0. For development, the [`flapi_312` manifest](#development-environment)
already includes all three servers and Dash. It selects a Robyn binary
for each supported platform independently of the published `all` bundle.

### Selecting Robyn

Set `app_type: robyn` in YAML to start Robyn.

Robyn runs one process with one worker and uses `max_threads` for
synchronous Flapi handlers. It supports HTML, JSON, forms, static files
and LiveData without Flask or FastAPI. Dash is optional.
Use parsed fields for multipart forms. Robyn exposes a partial multipart
body and Flapi reconstructs query strings from decoded pairs, so avoid
relying on exact wire bytes for those inputs.

On Robyn, a `HEAD` request runs the registered `GET` handler and omits
the response body. Keep side effects out of `GET` handlers. The shutdown
endpoint ignores `HEAD`. Automatic `OPTIONS` responses also run the proxy
check. With `use_proxy: true`, a browser preflight without the required
proxy headers receives HTTP 403.

For Flask with Dash, use `pixi add ionbus::ionbus-flapi-flask-dash`,
`conda install -c ionbus -c conda-forge ionbus-flapi-flask-dash`, or
`pip install "ionbus-flapi[flask,dash]"`. The pip `dash` extra
installs Dash without the FastAPI adapter.

For FastAPI with Dash, use `ionbus-flapi-all` with Conda or Pixi, or
`pip install "ionbus-flapi[fastapi-dash]"`. When upgrading, replace
`[fastapi,dash]` with `[fastapi-dash]` to include `a2wsgi`. The `all`
extra still includes it. Dash brings in Flask even on
FastAPI, where Flapi uses `a2wsgi` to mount the Dash application because
Starlette deprecated its WSGI middleware. Check
`get_flapi().supports_dash` after initialization before importing and
registering optional Dash endpoints. The example server does this automatically.

### Request behavior

Flapi uses the last value of each repeated query parameter on every
backend. For `?z=1&z=2`, both `get_request_context().args["z"]` and
`get_request_context().query_params["z"]` return `"2"`. This changes
the previous Flask behavior. Native framework request objects retain
their own query APIs.

When `use_proxy: true`, configure a trusted reverse proxy to supply
`X-Forwarded-Host` and the authenticated `X-Webauth-User`. Restrict direct
access to the backend and strip client-supplied identity and forwarding
headers, including underscore variants, before setting these values.
Flapi relies on the proxy to authenticate the user.

Denied requests return HTTP 403 on all backends, including direct Dash
pages, assets, callbacks and LiveData streams. Flask and FastAPI apply
the check to all HTTP routes, including static files and FastAPI docs.
Robyn's native static directory is served separately. Keep private files
out of that directory. Ambiguous comma-separated usernames are rejected.

### Development environment

The default `flapi_312` setup includes Flask, Waitress, FastAPI, Uvicorn,
Dash, a2wsgi, Robyn 0.88.x, the example dependencies and development tools.
All commands below use prebuilt packages. Run them from the Flapi checkout
(`cd ionbus_flapi` in the example server).

| Machine | Python environment | Robyn source |
| --- | --- | --- |
| Windows Intel x64 | Pixi `win-64` | conda-forge |
| Linux Intel x64 | Pixi `linux-64` | conda-forge |
| Mac with Apple Silicon | Pixi `osx-arm64` | PyPI wheel |
| Windows ARM64, native | [uv with Windows ARM64 wheels](dev/arm64.md#native-windows-arm64) | Requires additional prebuilt wheels |
| Windows 11 ARM64, x64 fallback | [Pixi under Windows emulation](dev/arm64.md#windows-11-x64-fallback) | conda-forge |
| Windows ARM64, Linux under WSL 2 | [uv in ARM64 Linux](dev/arm64.md#arm64-linux-under-wsl-2) | PyPI wheels |

**Windows x64, Linux x64 and Apple Silicon.** Install [Pixi](https://pixi.sh/)
and use the [development manifest](dev/pixi.toml). It configures both
channels, selects the platform packages and disables PyPI source builds.

```sh
pixi install --manifest-path dev/pixi.toml
pixi run --manifest-path dev/pixi.toml python -c "import flask, fastapi, dash, robyn, ionbus_utils; print(robyn.__version__)"
```

For a new home-directory project using the IonBus activation helpers,
copy `dev/pixi.toml` into an empty `~/pixi_projects/flapi_312/`
(`%USERPROFILE%\pixi_projects\flapi_312\` on Windows) instead. Run
`pixi install` there, then use `activate-env flapi_312` from the example
server directory. Keep any existing manifest and detached environment settings.

**Existing Apple Silicon environment.** If you already have the Flask,
FastAPI and Dash setup, run these commands in your `flapi_312` Pixi project.
The Conda pin keeps Pixi from selecting uvloop 0.23, which conflicts with
Robyn 0.88.0. Windows does not use uvloop.

```sh
pixi add "uvloop=0.22.1"
pixi add --pypi "robyn>=0.88.0,<0.89"
```

**Windows ARM64.** Follow the [ARM64 installation guide](dev/arm64.md).
Public PyPI lacks native wheels for Robyn, watchdog and PyArrow at the
required versions. Windows 11 on ARM can use the Intel Windows environment
under x64 emulation. WSL 2 offers a separate ARM64 Linux option.

To run the example server tests from its root with the in-checkout Pixi
setup, use `pixi run --manifest-path ionbus_flapi/dev/pixi.toml python -m pytest`.

## Quick Start

### 1. Create a Config File

Create `config/windows.yaml` (or `linux.yaml`):

```yaml
app_type: fastapi  # or "flask" or "robyn"
host: 0.0.0.0
port: 5080
proxy_prefix: MyApp
title: My Application
shutdown_code: "secret123"  # Optional: enables /shutdown endpoint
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
python app.py config/windows.yaml
```

Visit `http://localhost:5080/MyApp/` to see your endpoints.

## Core Concepts

### FlapiPage

The main container for building HTML pages:

```python
from ionbus_flapi import FlapiPage

page = FlapiPage(
    title="My Page",
    objects=[...],           # List of components or strings
    theme_toggle=True,       # Show theme toggle button
    refresh_in_seconds=30,   # Auto-refresh interval
)
```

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
columns. Saved editing supports flat grids on pages without a live stream.
A stream could change rows underneath the saved snapshot used by Cancel.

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

### Cookies

Set cookies for persistence:

```python
from ionbus_flapi import set_cookie

set_cookie("my_preference", "value")
```

## Themes

Flapi supports three themes: `system`, `light`, and `dark`.

The theme toggle button cycles through themes when clicked. To add it:

```python
FlapiPage(title="My Page", objects=[...], theme_toggle=True)
```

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

## Server Shutdown

Configure graceful server shutdown with callbacks.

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
import threading
from datetime import datetime

from ionbus_flapi import (
    EventStreamManager, EventStreamTypes, FlapiPage, HtmlComponent,
    get_flapi, get_shutdown_event, register_endpoint,
)

clock = EventStreamManager("Clock", modes=EventStreamTypes.DIV)

def live_page():
    return FlapiPage(
        title="Server clock",
        stream=(clock, "seconds"),
        objects=[HtmlComponent(html='<div id="time">Waiting...</div>')],
    )

def publish_time():
    while not get_shutdown_event().wait(1):
        if clock.has_subscriptions():
            clock.broadcast_event("seconds", {
                "MessageType": "div",
                "DivId": "time",
                "Html": datetime.now().strftime("%H:%M:%S"),
            })

def initialize():
    clock.register(get_flapi())
    register_endpoint(None, "clock", live_page, ep_description="Server clock")
    threading.Thread(target=publish_time, daemon=True).start()
```

Call this module's `initialize()` once after `ionbus_flapi.initialize()`
and before `serve()`. Open `clock` under the configured URL prefix. The page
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

All pages ignore duplicate deliveries and stop on a new stream ID,
sequence gap or queue overflow. On ordinary Continue pages, an update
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
| `TREE_GRID` | Update cells in existing tree rows by key |
| `DIV` | Update div innerHTML |
| `LINE_PLOT` | Extend Plotly line chart |
| `OHLC_PLOT` | Extend Plotly OHLC chart |

Combine types with `|`: `EventStreamTypes.GRID | EventStreamTypes.DIV`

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

Use the `example` extra for FastAPI, Dash and Matplotlib.
Flapi already gets PyArrow through `ionbus-utils` for reading Parquet files.
Choose a new directory for the examples.

```bash
python -m pip install "ionbus-flapi[example]"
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

The example revision follows the installed package version. Use `--port 8080`
or `--prefix Demo` to customize the local URL.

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

### Create a starter project

Use the setup script to create a new project:

```bash
python -m ionbus_flapi.setup_project my_new_project
```

This creates the full directory structure with a sample endpoint.

### Host the browser libraries locally

For a new FastAPI project, run

```bash
python -m pip install "ionbus-flapi[fastapi]"
python -m ionbus_flapi.setup_project my_app --local-assets
cd my_app
python app.py config/linux.yaml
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

At startup Flapi scans the local folders once and chooses the highest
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

Managed local versions take precedence over `jqx_local`,
`plotly_local` and `plotly_version`. Set `local_assets: false` in the app
configuration to return to the previous behavior without deleting files.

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

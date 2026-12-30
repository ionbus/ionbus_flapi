# Installing Ionbus Flapi

[Back to the quick start](readme.md#quick-start) · [Framework reference](REFERENCE.md)

## Recommended installation

Choose one command for your environment. Pixi workspaces need the
`ionbus` and `conda-forge` channels.

| Tool | Install the `all` bundle |
|---|---|
| pip | `python -m pip install "ionbus-flapi[all]"` |
| Pixi | `pixi add ionbus::ionbus-flapi-all` |
| Conda | `conda install -c ionbus -c conda-forge ionbus-flapi-all` |

The bundle includes Flask, FastAPI and Dash. It also includes two
dependencies for the [example server](examples/README.md). Matplotlib
powers the chart comparison in `Plots/Plots`. openpyxl builds the
server-generated Excel workbook in `Grids/Downloads`. Neither package
is required to serve a basic FastAPI page.

Both quick-start projects set `app_type: fastapi` in `config/local.yaml`.
A custom configuration that omits `app_type` retains the Flask default.

## Backend packages

Robyn is an optional third backend. Use `ionbus-flapi[all,robyn]` with pip for all
three servers and Dash. See [why Robyn is separate](#why-robyn-is-separate)
for platform-specific commands.

**Upgrading?** The base package now installs only shared dependencies.
Update your environment files before recreating an environment. For the
previous set of servers and Dash, replace `ionbus-flapi` with
`ionbus-flapi-all` for Conda or Pixi, or `ionbus-flapi[all]` for pip.
Existing environments may still have previously installed servers.

Choose one package. Each backend package installs the matching Flapi core
and its server dependencies automatically. Set `app_type` in YAML to select
the server at startup. The core package can use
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
| `flask` or `fastapi` | `ionbus-flapi-all` | `ionbus-flapi[all]` | Flask, Waitress, FastAPI, Dash, a2wsgi, Matplotlib and openpyxl |
| Any of the three | `ionbus-flapi-all` plus `ionbus-flapi-robyn` where available | `ionbus-flapi[all,robyn]` | Everything in `all` plus Robyn |

For a smaller pip installation focused on the example server,
`ionbus-flapi[example]` includes FastAPI with Dash, Matplotlib and openpyxl.
It omits Waitress. Dash still brings in Flask. If you installed `all`,
you can go straight to `python -m ionbus_flapi.setup_project my_demo --example`.

For a basic FastAPI server without the example dependencies, choose one command below.
For Pixi, configure the `ionbus` and `conda-forge` channels in your workspace.

```bash
pixi add ionbus::ionbus-flapi-fastapi
conda install -c ionbus -c conda-forge ionbus-flapi-fastapi
pip install "ionbus-flapi[fastapi]"
```

### Why Robyn is separate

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

### Dash integrations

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

### Refresh the package graph before a release

From the repository root, run `python dev/refresh_graph.py` in a
development environment with Python 3.11+, ionbus-build and Graphify
(tested with graphifyy 0.9.130). Review the changes under `graphify-out/`
alongside the source and documentation changes before tagging.

The script uses local parsers for the Python, JavaScript and Markdown
files selected for installation. It makes no model calls. The package
includes the JSON graph, Markdown report and HTML viewer. End users
can read these files without installing Graphify.

# Live grid browser checks

Run `python -m pytest tests` for the automated suite. The three Playwright
scripts below run separately. They exercise real jqWidgets in WebKit and
Chromium. WebKit coverage does not include the Safari application itself.

Use a local example server running the source under review with the
LiveData and Grids examples enabled. The scripts require Node.js,
the `playwright` package and its WebKit and Chromium browser binaries.
From the ionbus_flapi repository root, adjust the port and prefix to match
your server. Use `127.0.0.1` and keep the trailing slash.

```sh
node tests/grid_startup.cjs http://127.0.0.1:5080/Example_Flapi/
node tests/snapshot_reconnect.cjs http://127.0.0.1:5080/Example_Flapi/
node tests/snapshot_view.cjs http://127.0.0.1:5080/Example_Flapi/
```

- `grid_startup.cjs` checks sizing, delayed visibility, one-time startup,
  streaming order, editing and saved settings. The hidden L2 case waits
  6.5 seconds to exceed the old subscription queue window.
- `snapshot_reconnect.cjs` starts a temporary loopback proxy and interrupts
  two live responses. It verifies subscription reuse and recovery after
  the original subscription becomes unavailable.
- `snapshot_view.cjs` uses the L2 page's stream client with controlled rows
  to check sorting, filtering, paging, scroll and selection when records
  move or disappear.

Each script exits with a nonzero status on failure. Repeat for Robyn,
FastAPI and Flask when reviewing a change that affects all three backends.

# Changelog

## Unreleased

### Breaking change

The base `ionbus-flapi` package no longer installs Flask, FastAPI, Dash or
their server dependencies. To keep both servers and Dash, use
`ionbus-flapi-all` with Conda or Pixi, or `ionbus-flapi[all]` with pip.
For one server, install `ionbus-flapi-flask` or `ionbus-flapi-fastapi`
with Conda or Pixi. These correspond to the pip extras `[flask]` and
`[fastapi]`. See the [installation guide](readme.md#installation).
The YAML `app_type` setting still defaults to `flask`.

### Added

Select the experimental Robyn backend with `app_type: robyn` after installing
`ionbus-flapi[robyn]`. It serves pages, APIs and LiveData without Flask or
FastAPI. Install `ionbus-flapi[robyn,dash]` for experimental in-process
Dash support on the same port.

`ionbus-flapi-flask-dash` installs Flask, Waitress and Dash without FastAPI.
The matching pip command is `pip install "ionbus-flapi[flask,dash]"`.

### Fixes

Dash iframes opened through a wrapper URL ending in a slash now resolve
sibling app names correctly. Site-root paths retain their leading slash.
Pass raw query parameter values to `DashComponent` because it now handles
URL encoding.

The Robyn Dash adapter preserves repeated request cookies and list-valued
headers when forwarding requests to Flask.

The index now renders ungrouped routes on all backends and respects
`show_in_dir=False` for hidden routes.

Unknown URLs now return HTTP 404 on Flask and FastAPI while retaining the
custom error page and home link.

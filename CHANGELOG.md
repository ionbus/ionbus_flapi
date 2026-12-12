# Changelog

## Unreleased

### Breaking change

The base `ionbus-flapi` package no longer installs Flask, FastAPI, Dash or
their server dependencies. To keep both servers and Dash, use
`ionbus-flapi-all` with Conda or Pixi, or `ionbus-flapi[all]` with pip.
For one server, follow the [installation guide](readme.md#installation).
The YAML `app_type` setting still defaults to `flask`.

### Fixes

Unknown URLs now return HTTP 404 on Flask and FastAPI while retaining the
custom error page and home link.

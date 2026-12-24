# Flapi examples

Start with [app.py](app.py) for endpoint registration. Each group has an
`endpoints.py` with an `initialize` function.

- [APIs](APIs/endpoints.py) demonstrates API routes.
- [Dash](Dash/endpoints.py) embeds Dash applications.
- [Forms](Forms/endpoints.py) includes JavaScript forms and dependent choices.
- [Grids](Grids/endpoints.py) includes frozen panes and click handlers.
- [Layout](Layout/endpoints.py) shows page layouts.
- [LiveData](LiveData/endpoints.py) demonstrates live updates.
- [Plots](Plots/endpoints.py) builds charts.

To run a writable copy, install `ionbus-flapi[example]` and use
`python -m ionbus_flapi.setup_project my_demo --example`. From `my_demo`,
run `python app.py config/local.yaml`. The example reads files from
`sampleData` relative to the working directory.

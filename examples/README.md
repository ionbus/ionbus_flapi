# Flapi examples

Start with [app.py](app.py) for endpoint registration. Each group has an
`endpoints.py` with an `initialize` function.

To run a writable copy, install `ionbus-flapi[example]` and use
`python -m ionbus_flapi.setup_project my_demo --example`. From `my_demo`,
run `python app.py config/local.yaml`. The example reads files from
`sampleData` relative to the working directory.
Single DataFrames use Parquet or CSV. The L2 dictionary of frames stays
in `l2Frames.pkl.gz`. Only load trusted pickle files.

Setup copies the project offline. The browser uses CDNs by default.
For local hosting run `python -m ionbus_flapi.download_javascript`
inside `my_demo` and restart, or add `--local-assets` when creating it.

## Find a working example

Open the [local example directory](http://127.0.0.1:5080/Example_Flapi/)
after starting the server. The paths below are relative to its URL prefix.

| I want to… | Open | Start in Python |
|---|---|---|
| Return query parameters as JSON | `APIs/mirror?symbol=AAPL` | [api_mirror_function](APIs/endpoints.py) |
| Embed a Dash application | `Dash/flaskDash` | [flask_dash](Dash/endpoints.py) |
| Filter option choices by ticker | `Forms/OptionSuggestions` | [option_form and suggest_options](Forms/endpoints.py) |
| Submit a form without reloading | `Forms/Simple_JS_Form` | [simple_js_form](Forms/endpoints.py) |
| Pin a row label and column headers | `Grids/FreezePanes` | [freeze_panes_endpoint](Grids/endpoints.py) |
| Highlight cells based on values | `Grids/ColorGrid` | [color_grid_endpoint](Grids/endpoints.py) |
| Group positions by account or symbol | `Grids/PositionsGrid` | [positions_endpoint](Grids/endpoints.py) |
| Open details from a grid click | `Layout/ClickHooks` | [clickhooks_endpoint](Layout/endpoints.py) |
| Compare Plotly and Matplotlib | `Plots/Plots` | [plots_endpoint](Plots/endpoints.py) |
| Stream prices into a flat table | `LiveData/live_prices` | [live_prices_endpoint](LiveData/endpoints.py) |
| Replay a level 2 order book | `LiveData/l2_book` | [l2_book_endpoint](LiveData/endpoints.py) |
| Append prices and candles | `LiveData/live_plots` | [live_plots_endpoint and _plot_updates](LiveData/endpoints.py) |
| Update a tree in place | `LiveData/live_tree` | [live_tree_endpoint and _tree_update](LiveData/endpoints.py) |

## Live plots

Open [live plots](http://127.0.0.1:5080/Example_Flapi/LiveData/live_plots).
Wait for four simulated AAPL prices. The first candle should appear after
about two seconds. Its high and low are the extremes of those four ticks.
Try **Pause** for ten seconds. The plots freeze while the queued event
count grows. **Resume** fills in prices and candles at their original times.
The same controls work for live tables, tree grids and numeric displays.
Updates replay in order as fast as the page can process them.

In [LiveData/endpoints.py](LiveData/endpoints.py), follow the path from
`_data_generation_thread` to `_plot_updates`. The page subscribes with
`stream=(_esm, "plots")`. Send a point to the same channel as follows.

```python
_esm.broadcast_event("plots", {
    "MessageType": "line_plot",
    "PlotName": "PriceLine",
    "Points": [{"name": "AAPL", "x": now.isoformat(), "y": price}],
    "MaxPoints": 120,
})
```

`PlotName` matches the PlotlyComponent name. Each point's `name` matches a
trace in that chart. To add MSFT, create a second named scatter trace and
append an MSFT point to the same list. Use plain lists for the initial
trace arrays. For candles, send `ohlc_plot` with `open`, `high`, `low` and
`close` in place of `y`. The two plots retain 120 prices and 30 candles.

## Live tree grid

Open the [live tree](http://127.0.0.1:5080/Example_Flapi/LiveData/live_tree).
Expand Growth, select AAPL and leave Income collapsed. The selection stays
put and both account totals change. Expand Income to see its AAPL holding.

`_positions` creates the initial DataFrame. Its `id` and `parent` columns
define the hierarchy. Each subsequent message can change just one cell.

```python
_esm.broadcast_event("positions", {
    "MessageType": "tree_grid",
    "GridName": "Holdings",
    "UpdateId": "id",
    "Rows": [{"id": "Growth-AAPL", "Value": 7200.00}],
})
```

Use a stable, unique key per holding. AAPL alone would identify two rows.
The server computes account totals in `_positions` and sends them as
separate rows in the same batch. The client updates existing cells only.
Unknown IDs are ignored. Adding, removing or moving branches requires
rebuilding the hierarchy.

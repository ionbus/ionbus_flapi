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

**Goal** — Update a holding and its parent total without rebuilding the
tree or moving the selection. This example generates prices locally.

### Try it

1. Open the [live tree](http://127.0.0.1:5080/Example_Flapi/LiveData/live_tree).
   Expand Growth and select AAPL. Leave Income collapsed.
2. Watch Growth and Income change every half second. Expand Income.
   Both accounts own AAPL, but Growth holds 40 shares and Income holds 15.
3. Click **Pause**, wait a few seconds and click **Resume**. The page
   replays the queued prices. Check that your selection stays in place.

### Trace one price change

Open [LiveData/endpoints.py](LiveData/endpoints.py). `initialize()`
registers `live_tree_endpoint()`. The endpoint builds a DataFrame from
`_positions()` and subscribes to the `positions` channel. The tree uses
`id` for row identity and `parent` for the account each holding belongs to.

Try this from a Python prompt in the generated project directory.
It uses fixed prices so you can check the arithmetic without a running server.

```python
from LiveData.endpoints import _stock_prices, _tree_update

prices = dict.fromkeys(_stock_prices, 10.0)
prices["AAPL"] = 11.0
message = _tree_update(prices)
values = {row["id"]: row["Value"] for row in message["Rows"]}
print(values["Growth-AAPL"], values["Growth"])  # 440.0 1290.0
print(values["Income-AAPL"], values["Income"])  # 165.0 865.0
```

The background thread sends that same kind of message on each tick.

```python
_esm.broadcast_event("positions", _tree_update(_stock_prices))
```

The channel must match the page subscription. In each `tree_grid` message,
`GridName` matches the component name (`Holdings`) and `UpdateId` matches
the tree key (`id`). The server sends parent totals in the same batch as
the holdings, so collapsed accounts stay current.

### Change one setting

In your writable demo copy, change Growth's AAPL quantity in `_HOLDINGS`
from 40 to 50. Restart the server and refresh the page. Growth should
show 50 shares and Income should still show 15. At the fixed prices above,
Growth now totals 1,400 and Income still totals 865.

Keep each row ID unique. AAPL alone would match two rows. Unknown IDs are
ignored, and adding, removing or moving branches requires rebuilding the tree.

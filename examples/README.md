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
| Verify the entire P&L table | `LiveData/verified_pnl` | [VerifiedPnL](LiveData/verified_pnl.py) |
| Stream prices into a flat table | `LiveData/live_prices` | [live_prices_endpoint](LiveData/endpoints.py) |
| Replay a level 2 order book | `LiveData/l2_book` | [l2_book_endpoint](LiveData/endpoints.py) |
| Append prices and candles | `LiveData/live_plots` | [live_plots_endpoint and _plot_updates](LiveData/endpoints.py) |
| Update a tree in place | `LiveData/live_tree` | [live_tree_endpoint and _tree_update](LiveData/endpoints.py) |

## One form, two grids and a chart

Open the [account report](http://127.0.0.1:5080/Example_Flapi/Forms/AccountReport).
The report opens with simulated weekday P&L from January 5 through
March 31, 2026. Growth has 62 days and Income starts January 6 with 61.
The positions grid scrolls independently. Both dates are inclusive. Click **Apply filters** after changing the account or dates.
Bookmark the resulting URL to open the same selection again.

| Try this | What to check |
|---|---|
| Growth, January 5–7 | The six positions sum to $170. The symbol grid shows AAPL $140 and MSFT $30. The three bars show $90, −$40 and $120. |
| Income, January 6–7 | The symbol grid shows AAPL −$15 and IBM $35. The chart shows $40 and −$20. Both give a net $20. |
| Income, January 5 only | This account has no positions yet. The form stays available and the previous results disappear. |

### How the views stay in sync

[Forms/endpoints.py](Forms/endpoints.py) registers `AccountReport`.
In [account_report.py](Forms/account_report.py), `FormComponent` submits
a GET request to the same page. The handler reads `account`, `start` and
`end` from the URL and filters `POSITIONS` once. The first grid displays
those rows. The second grid and chart group them in different ways.

Try the same calculation in a Python prompt in the generated demo directory.

```python
from Forms.account_report import POSITIONS

rows = POSITIONS.loc[
    (POSITIONS["Account"] == "Income")
    & POSITIONS["Date"].between("2026-01-06", "2026-01-07")
]
print(rows.groupby("Symbol")["PnL"].sum().to_dict())
print(rows.groupby("Date")["PnL"].sum().to_dict())
```

Change the start date to January 7 in both Python and the form. The grid
should have two positions and the only bar should show −$20. To adapt the
example, replace `POSITIONS` with your own rows using the same columns and
ISO dates. The form choices come from the data.

## Live plots

**Goal** — Use one simulated AAPL feed to update a line chart every half
second and a candlestick chart every four prices. No market data account
is required.

### Try it

1. Open [live plots](http://127.0.0.1:5080/Example_Flapi/LiveData/live_plots).
   Watch the line grow. A new candle appears about every two seconds.
2. Click **Pause** for ten seconds. Hover over the last candle and find
   the line point at the same time. The candle's close matches that price.
   Its high and low are the extremes of the four prices in the group.
3. Click **Resume**. The queued points replay in order with their original
   timestamps. The charts keep the latest 120 prices and 30 candles.
   A long pause can replay more points than the charts retain.

### Trace four prices through Python

Open [LiveData/endpoints.py](LiveData/endpoints.py). `initialize()` registers
`live_plots_endpoint()`, which creates two empty charts and subscribes to
the `plots` channel. On each tick, `_data_generation_thread()` adds the
price to a list called `bar` and sends the events from `_plot_updates()`.

Run this in a Python prompt from the generated project directory. It uses
four fixed prices and needs no running server.

```python
from datetime import datetime, timedelta
from LiveData.endpoints import _plot_updates

start = datetime(2026, 1, 1, 10, 30)
bar = []
for tick, price in enumerate([10, 12, 8, 11]):
    bar.append(price)
    now = start + timedelta(milliseconds=500 * tick)
    events = _plot_updates(now, bar)
    if len(events) == 2:
        point = events[1]["Points"][0]
        print(point["open"], point["high"], point["low"], point["close"])
        bar.clear()
```

Expect one line of output, `10 12 8 11`. Each call returns a `line_plot`
event for the latest price. The fourth call also returns an `ohlc_plot`
event. Clearing the list starts the next candle.

The server publishes both kinds of events with
`_esm.broadcast_event("plots", _plot_updates(now, bar))`.
`PlotName` matches the component (`PriceLine` or `PriceBars`), and a
point's `name` matches its Plotly trace (`AAPL`). To plot MSFT alongside
AAPL, create a second named scatter trace with empty Python lists for
`x` and `y`, then add its point to the line event's `Points` list.

### Change one setting

In your writable demo, change `TICKS_PER_CANDLE` from 4 to 2. Rerun the
snippet in a fresh Python session. You should see two candles.

```text
10 12 10 12
8 11 8 11
```

Restart the server and reload the page. The line still updates every half
second, but a candle now arrives about once a second. With the same
`MaxPoints` limits, the candles cover roughly 30 seconds and the line
covers roughly a minute.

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

## Verified P&L

Open [verified positions](http://127.0.0.1:5080/Example_Flapi/LiveData/verified_pnl).
AAPL changes twice a second. MSFT and IBM stay fixed. Each update contains
one row, but the server periodically sends a checksum covering all three.

1. Sort by symbol and filter to AAPL. The verified revision above the grid
   keeps advancing. Hidden positions still count.
2. Pause for ten seconds. The verified revision stays put until you resume
   and replay the queued updates.
3. Clear the filter. Click **Simulate a $1 error in two positions**.
   MSFT gains 100 cents and IBM loses 100 cents in this browser tab.
   The total is unchanged. Within a few seconds **Data out of sync**
   appears and the page freezes.
4. Choose **Reload**. Check that MSFT is back to 1,250 cents and IBM to
   −450, and that the fresh snapshot is verified.

In [verified_pnl.py](LiveData/verified_pnl.py), `page()` renders the initial
snapshot under the same lock that `publish()` uses to advance the revision.
Try changing `FrameVerification` to `FrameVerification(every_updates=1)`
in your demo copy and restart. Every AAPL tick now checks all three rows.

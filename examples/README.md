# Flapi examples

Start with [app.py](app.py) for endpoint registration. Each group has an
`endpoints.py` with an `initialize` function.

Keep the short navigation label in `ep_description`. Write the instructions
in `FlapiPage(intro_markdown=...)` alongside the handler. The example server
links to the Python file that implements the page, including helpers such as
`Forms/account_report.py`. Put longer guides in `static/docs/`, such as
[the Python API walkthrough](static/docs/api.md).

With the recommended `all` bundle installed, create a writable copy using
`python -m ionbus_flapi.setup_project my_demo --example`. From `my_demo`,
run `python app.py config/local.yaml`. The example reads files from
`sampleData` relative to the working directory.
Single DataFrames use Parquet or CSV. The L2 dictionary of frames stays
in `l2Frames.pkl.gz`. Only load trusted pickle files.

Choose **Explore the example server** on the homepage to open the
[rendered Markdown guide](http://127.0.0.1:5080/Example_Flapi/markdown/docs/)
or view its [raw source](http://127.0.0.1:5080/Example_Flapi/static/docs/README.md).
Edit `static/docs/README.md` and refresh. Follow the relative link to
`themes.md` to see an embedded image. To browse the static tree, set
`static_directory_listing: true` in `config/local.yaml`, restart and visit
[the static index](http://127.0.0.1:5080/Example_Flapi/static/).
Directory listings are off by default.

The index shows the running Flapi version. Each section heading links to
its `endpoints.py`. Each numbered GitHub link shows
the release that supplied that file. Linked development projects use the
nearest release tag on the current branch. **main** follows development.
Groups added after that tag link only to **main**.

From this project directory, preview an upgrade after installing a newer Flapi.

```bash
python -m ionbus_flapi.setup_project . --update-examples --dry-run
```

Remove `--dry-run` to apply. Every update requires `.flapi-examples.json`.
The default preserves edits and deletions. Check imports if the updater
warns about a partially updated group.

To overwrite or restore **only** selected files or groups, name them after
`--force`. For example, preview restoring the grid paging example with

```bash
python -m ionbus_flapi.setup_project . --update-examples --force Grids/paged.py --dry-run
```

Use `--force Grids` for the entire group. Bare `--force` overwrites all
bundled examples, including this guide, the launcher, sample data,
the example Markdown files in `static/docs/` and `static/images/ionbus_flapi.png`.
Config and other static files stay untouched. Refreshed links in this guide use
the current port and prefix in `config/local.yaml`.

Setup copies the project offline. The browser uses CDNs by default.
For local hosting run `python -m ionbus_flapi.download_javascript`
inside `my_demo` and restart, or add `--local-assets` when creating it.
The default `asset_source: auto` selects local libraries when the full
set is available. Use `local` to require them or `cdn` to force web hosting.
Startup logs the selection and never downloads libraries.

## Find a working example

Open the [local example directory](http://127.0.0.1:5080/Example_Flapi/)
after starting the server. The paths below are relative to its URL prefix.

| I want to… | Open | Start in Python |
|---|---|---|
| [Test two authenticated users](#local-caddy-and-two-users) | `Grids/WhoAmI` (proxy only) | [identity.py](Grids/identity.py) |
| [Resolve competing edits](#shared-positions) | `Grids/SharedPositions` (proxy only) | [collaborative.py](Grids/collaborative.py) |
| Return query parameters as JSON | `APIs/mirror?symbol=AAPL` | [api_mirror_function](APIs/endpoints.py) |
| Embed a Dash application | `Dash/flaskDash` | [flask_dash](Dash/endpoints.py) |
| Filter option choices by ticker | `Forms/OptionSuggestions` | [option_form and suggest_options](Forms/endpoints.py) |
| Submit a form without reloading | `Forms/Simple_JS_Form` | [simple_js_form](Forms/endpoints.py) |
| [Save grid preferences](#saved-grid-settings) | `Grids/SavedSettings` | [saved_settings](Grids/endpoints.py) |
| [Download grid rows or a server report](#download-orders) | `Grids/Downloads` | [downloads.py](Grids/downloads.py) |
| [Edit and save positions](#edit-and-save-positions) | `Grids/EditPositions` | [edit_positions.py](Grids/edit_positions.py) |
| Pin a row label and column headers | `Grids/FreezePanes` | [freeze_panes_endpoint](Grids/endpoints.py) |
| Highlight cells based on values | `Grids/ColorGrid` | [color_grid_endpoint](Grids/endpoints.py) |
| Group positions by account or symbol | `Grids/PositionsGrid` | [positions_endpoint](Grids/endpoints.py) |
| Render a report in light or dark mode | [Layout/Markdown_Endpoint](http://127.0.0.1:5080/Example_Flapi/Layout/Markdown_Endpoint) | [markdown_endpoint](Layout/endpoints.py) |
| Open details from a grid click | `Layout/ClickHooks` | [clickhooks_endpoint](Layout/endpoints.py) |
| Compare Plotly and Matplotlib | `Plots/Plots` | [plots_endpoint](Plots/endpoints.py) |
| [Pause and replay three views](#live-portfolio-dashboard) | `LiveData/dashboard` | [Dashboard](LiveData/dashboard.py) |
| Verify the entire P&L table | `LiveData/verified_pnl` | [VerifiedPnL](LiveData/verified_pnl.py) |
| Stream prices into a flat table | `LiveData/live_prices` | [live_prices_endpoint](LiveData/endpoints.py) |
| Replay a level 2 order book | `LiveData/l2_book` | [l2_book_endpoint](LiveData/endpoints.py) |
| Append prices and candles | `LiveData/live_plots` | [live_plots_endpoint and _plot_updates](LiveData/endpoints.py) |
| [Move a holding between accounts](#dynamic-tree) | `LiveData/dynamic_tree` | [transfer_rows](LiveData/endpoints.py) |
| [Resume dependent daily calculations](#daily-positions) | `DailyData/positions` | [DailyData/endpoints.py](DailyData/endpoints.py) |
| [Cache startup data](#opening-prices) | `LiveData/opening` | [startup.py](LiveData/startup.py) |
| [Track a submitted report](#background-reports) | `LiveData/reports` | [reports.py](LiveData/reports.py) |
| [Page and export orders](#server-paged-orders) | `Grids/PagedOrders` | [paged.py](Grids/paged.py) |
| Update a tree in place | `LiveData/live_tree` | [live_tree_endpoint and _tree_update](LiveData/endpoints.py) |

## Call the APIs from Python

With the server running, open [APIs/client.ipynb](APIs/client.ipynb) in
VS Code or Jupyter and run all cells with the Flapi example environment.
The notebook starts with [the mirror](http://127.0.0.1:5080/Example_Flapi/APIs/mirror?symbol=AAPL)
and loads the five largest West desk orders into pandas.

Use `local` for a direct connection or `caddy` with the
[local proxy](#local-caddy-and-two-users). For other HTTPS gateways, try
`basic` or `bearer` if supported. Cloudflare Access users can choose
`interactive`, `cached` or `service`. See the
[API walkthrough](http://127.0.0.1:5080/Example_Flapi/markdown/docs/api.md)
for the setup and plain Python examples.

## Saved grid settings

Open [Saved grid settings](http://127.0.0.1:5080/Example_Flapi/Grids/SavedSettings)
in the example server. The [Python handler](Grids/endpoints.py) uses
`name="OrderPreferences"` and `save_settings=True`. Always choose a stable
name unique on the page when saving preferences.

1. Move Date ahead of Order and widen Desk. Open **Columns** and show
   Reference. Leave at least one column visible.
2. Filter Desk to East, sort Shares descending and select 25 rows per page.
3. Reload. Check the layout, filter, sort and page size. Click **Reset
   Settings** and reload again. Order should come first, Reference should
   be hidden and each page should show ten unfiltered rows.
4. Try `save_settings=["column_order", "column_widths"]` in the handler.
   Only column arrangement and widths persist. The Columns menu appears
   when `column_visibility` is enabled.

Preferences, including filter text, stay in this browser profile.
Reset clears this grid's saved preferences without reloading the page.

## Download orders

Start the example server and open
[Download orders](http://127.0.0.1:5080/Example_Flapi/Grids/Downloads).
The grid receives 10,000 orders and shows 25 per page.

1. Filter **Desk** to **West**. The count should change to 150.
   Sort **Shares** descending, drag **Date** to the first column and
   switch to page three.
2. Choose **Current view** and **CSV**. The file has all 150 matching
   orders, sorted by Shares with Date first. Reference stays hidden.
3. Change to **Filtered data** and **Excel**. The workbook adds the
   hidden Reference column. Dates are Excel date cells.
4. Choose **All data** to get all 10,000 orders across both desks.
5. Click **Download full Excel report** below the grid. The server
   creates an Orders sheet and a Fills sheet. Each order has two fills
   whose quantities add up to the order's Shares. Grid filters have no
   effect on this report.

In [downloads.py](Grids/downloads.py), `downloads()` enables the browser
controls with `downloads=True`. Try `download_formats="csv"` and
`download_scopes="current"` to remove both selectors.

The separate `full_report()` endpoint generates 20,000 fill records only
when requested. It uses openpyxl, included in the `all` bundle and the
smaller pip `example` extra. Without it the server omits the report
route and shows an installation hint. Browser downloads still work.
For a real report, authorize the request and query only the records
available to the caller, even for a direct request to `Grids/FullReport`.

## Edit and save positions

Start the example server as described above and open
[Edit positions](http://127.0.0.1:5080/Example_Flapi/Grids/EditPositions).
Double-click a quantity to edit it and press Enter to finish. All three
modes share five positions in memory. Other browsers using the same
server process see saved values on reload. Restart to reset the data.

1. In **Changed rows**, sort by Symbol. Set AAPL to 51 and MSFT to −1.
   Click **Save**. MSFT gets a red border. Neither change was saved.
   Check the draft warning in the download bar. Click **Cancel** to
   restore both quantities and clear the warning.
2. Repeat those edits and save. This time correct MSFT to 31. Filter
   Symbol to AAPL and save again. Both edits are saved, including the
   hidden one. Clear the filter and reload to check.
3. Select **All rows**. Filter to AAPL and change its quantity to 52.
   Save sends all five positions, with just one entry in `changes`.
4. Select **Immediate**. Change AAPL to 53, then try −1. The rejected
   edit rolls back to 53 and a message explains the allowed range.

### What the server receives

[edit_positions.py](Grids/edit_positions.py) builds the grid in
`edit_positions()` and handles POST requests in `save_positions()`.
[The registration code](Grids/endpoints.py) connects both routes.
The handler uses `@require_json_post` to reject foreign origins and
unexpected content types before making changes. The grid stops waiting
after 30 seconds. Reload before retrying an unconfirmed save.
A single edit in Changed rows sends this JSON to `Grids/save_positions`.

```json
{
  "mode": "changed_rows",
  "key": "Symbol",
  "changes": [{"id": "AAPL", "field": "Quantity", "old": 40, "new": 51}],
  "rows": [{"Symbol": "AAPL", "Quantity": 51}]
}
```

For `all_rows`, the `rows` array includes every position. For `immediate`,
the browser omits `rows` and sends one change. The handler reads
`get_request_context().json`, checks the symbol, field, previous value
and quantity range, then applies the entire batch under one lock.
It ignores untouched values in `rows`. A successful batch returns
`{"ok": true, "message": "Saved 1 edit from 1 submitted row."}`.
For an invalid quantity the response identifies the cell.

```json
{
  "ok": false,
  "errors": [{"id": "AAPL", "field": "Quantity", "message": "AAPL — Enter a whole number from 0 to 1,000,000."}]
}
```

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

## Live portfolio dashboard

Open the [live portfolio](http://127.0.0.1:5080/Example_Flapi/LiveData/dashboard)
after starting the example server. A simulated price feed updates the
portfolio every half second.

1. Expand Technology. Compare the sector P&L with AAPL plus MSFT.
   The two sector totals add up to the portfolio row.
2. Click **Pause** for ten seconds. The queue should grow by about 20 ticks
   while both Tick columns and the chart stay still.
3. Click **Resume**. Once the queue drains, pause again. Check that the
   verified revision, portfolio tick and sector ticks agree. Hover over the
   last point. Its tick and P&L should match the portfolio row.
4. Look across the pause interval. Each consecutive tick has a point,
   including ticks received while replay was running. The chart retains
   the most recent 120 points. Reloading starts a new chart.

### How one tick reaches three views

[The price thread](LiveData/endpoints.py) calls
[`Dashboard.publish`](LiveData/dashboard.py) for subscribers. The
`snapshot` function rounds prices to cents before multiplying by shares.
It computes each sector and the portfolio from the same quotes. The tick
number becomes the summary revision, the tree's Tick column and the
chart's x coordinate.

```python
self.manager.broadcast_event(
    "dashboard",
    {"MessageType": "batch", "Messages": [totals, tree, plot]},
)
```

One batch takes one queue slot. Pause takes effect between batches. The
client waits for Plotly to finish before starting the next tick. The
checksum checks the portfolio row on every tick. It cannot detect a
display error in the tree or plot, which is why the walkthrough compares
all three views. The page takes its initial snapshot and subscribes under
the same lock used to publish, so no tick slips between those steps.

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
   Both branches start open. Select AAPL under Growth and collapse Income.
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
ignored in cell updates. For structural changes see [Dynamic tree](#dynamic-tree).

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

## Dynamic tree

Open [Live account transfers](http://127.0.0.1:5080/Example_Flapi/LiveData/dynamic_tree)
with both accounts expanded. Select Lot 42. Every four seconds it advances
one step. Growth adds 10 shares, updates to 20, transfers all 20 to Income
and removes the lot. Income starts the next cycle. Selection follows the
lot until deletion. Pause for twelve seconds and watch the queue count grow.
Resume applies every transfer in order. The browser may paint only the
final state during fast replay.

In [LiveData/endpoints.py](LiveData/endpoints.py), `dynamic_tree` subscribes
to `transfers`. The publisher sets `Snapshot=True` on a `tree_grid` message
with `GridName="Transfers"` and `UpdateId="id"`. Each snapshot contains
the entire tree, including totals. The account changes in `parent` while
the lot ID stays the same. For a reproducible check, run this in the demo.

```python
from LiveData.endpoints import transfer_rows, _stock_prices

prices = dict.fromkeys(_stock_prices, 10.0)
for step in range(4):
    rows = transfer_rows(prices, step)
    print([r["Value"] for r in rows if not r["parent"]])
# Growth and Income totals: [1350, 850], [1450, 850], [1250, 1050], [1250, 850]
```

Set `treegrid_expand=2` to open the first two levels at initialization.
Subsequent updates preserve branches the viewer collapses. Use the
[original tree](#live-tree-grid) for frequent price-only messages.

## Daily positions

Open [Daily positions](http://127.0.0.1:5080/Example_Flapi/DailyData/positions).
The page shows which stages are ready, when the next callback is due and
the last quote time. Reload after five minutes to see new simulated quotes.
The quotes run on a separate worker, so a slow daily query cannot delay them.

[app.py](app.py) passes `initialize_data=DailyData.endpoints.initialize_data`
to `register_endpoint_group`. [endpoints.py](DailyData/endpoints.py) registers
the route once. [daily.py](DailyData/daily.py) decides what to load and
returns the next time. Replace `build()` with your queries.

| New York time | Available data | What happens |
| --- | --- | --- |
| Before 03:00 | Yesterday's results | Serve that date until 03:00. |
| 03:00 | Positions | Cache symbols and shares. |
| 04:00 | Prices | Add closing prices to those positions. |
| 05:00 | Valuation | Multiply shares by the close. |
| 07:00 restart | All three caches | Reuse the earlier process's work. The next daily callback is tomorrow at 03:00. |

The example runs every calendar day. To change the business timezone,
set `DailyData: {timezone: Europe/London}` in the server YAML. Use
`DailyData: {timezone: null}` for local naive times or
`DailyData: {RunModule: false}` to skip this group.

### Try a restart

1. Set `example_cache_dir` to a new private directory. Start the server.
   With no usable cache it builds every stage due before serving requests.
2. Restart using the same directory. Look for **Warm cache**. In a container,
   mount persistent storage at the configured directory.
3. After 05:00, stop the server and move today's `prices_YYYYMMDD.pkl.gz`
   out of the `daily` subdirectory. Restart. The 03:00 positions can be
   served immediately. A background callback rebuilds prices and valuation.
   Synthetic calculations can finish before you open the page.

Each atomic gzip pickle records the revision of its input. A missing,
damaged or mismatched file invalidates the later stages. At startup a
usable partial result or yesterday's result allows immediate catch-up.
After a source failure the last published result stays available. Retries
start after five minutes and back off to at most one hour. The next stage
caps the delay, so a 04:35 failure retries at 05:00 instead of 05:15.
A background refresh checks for shutdown between stages. The next server
can resume from the last completed checkpoint. Disk write
errors are logged and the current calculation can still be served in memory.

Use **one writer per cache directory**. Multiple server processes can repeat
the same query and overwrite one another’s checkpoints. Atomic replacement
protects individual files but cannot coordinate a chain of writes. Give
each replica its own directory or designate an external producer.

Only read trusted pickles. Keep the default `.flapi-cache/daily` private
and outside the static tree. The example keeps dated files. Set a retention
policy for a long-running deployment.

## Opening prices

[Opening prices](http://127.0.0.1:5080/Example_Flapi/LiveData/opening)
loads in a worker when the server starts. To see a cold start, set
`example_cache_dir` in your server YAML to a fresh private directory
outside the static files. Restart and open the page immediately.
While it loads, try another page. After five seconds the prices appear.

Restart again. **Warm cache** should show the original load time.
[LiveData/startup.py](LiveData/startup.py) checks the business date,
columns and expected symbols before reuse. The default file is
`.flapi-cache/opening.pkl.gz` under the server working directory. Keep
this directory private, outside static files and version control. Check
its access permissions on Windows too. Pickle files can execute code
when loaded. A failed save shows **Fresh load · cache not saved** and
still serves the fresh data. The previous cache remains intact.

To simulate a new business day without waiting, run this from the demo.

```python
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from LiveData.startup import load

with TemporaryDirectory() as folder:
    for day in (9, 11, 12):
        print(load(Path(folder), date(2026, 1, day))[1])
# Fresh load, Warm cache, Fresh load
```

The example uses local weekdays, with Friday's prices on weekends.
It checks the date at startup. Holidays and scheduled refreshes are outside
this demo.

## Background reports

1. Open [Background report](http://127.0.0.1:5080/Example_Flapi/LiveData/reports)
   and click **Run report**. Bookmark the progress URL.
2. Choose **Open details**. Both tabs track the same job ID. Close the
   original tab, wait ten seconds, reopen the bookmark and download the
   CSV through **View result**. It contains ten batches.
3. Paste the bookmark into a separate private browser session. It should
   show an unavailable report. Try **Simulate a failure** on a new report.
   A failed report has no download.

[LiveData/reports.py](LiveData/reports.py) submits work only from a POST.
The progress and details pages poll `report_status` and recover after a
connection loss. Each lookup uses the job ID with the verified user when
available, otherwise with a random browser cookie.
The anonymous cookie uses HttpOnly and SameSite=Lax. Tabs in the same
browser profile share it. Each owner can retain ten reports. Clearing
cookies loses access to anonymous jobs and resets the anonymous limit.
For private production data use a trusted authenticated owner. The sample uses one server process.
Restarting it loses jobs. To try expiry quickly, change `JobStore(per_owner=10)` to
`JobStore(per_owner=10, ttl=15)` and revisit the bookmark 15 seconds after completion.

## Server-paged orders

Open [Server-paged orders](http://127.0.0.1:5080/Example_Flapi/Grids/PagedOrders).
Choose **West**, sort **Shares** descending and click **Next**.
The grid shows rows 26–50 of 25,000. CSV and Excel include all 25,000
matches in the same order. Excel requires openpyxl.

[Grids/endpoints.py](Grids/endpoints.py) registers the routes.
[Grids/paged.py](Grids/paged.py) generates a fixed SQLite dataset.
Try the [page API](http://127.0.0.1:5080/Example_Flapi/Grids/OrderPage?Desk=West&sort=Shares&direction=desc&offset=25&limit=25)
or call it directly from the demo directory.

```python
from Grids.paged import page

result = page(dict(Desk="West", sort="Shares", direction="desc", limit=25))
print(result["total"], len(result["rows"]))  # 25000 25
```

Change `page_size` on `PagedFrameComponent` to 50. The endpoint accepts
1–200 rows per request. Sorting ties use OrderId. Apply access rules in
`query` before counting, paging or exporting. For data that changes while
browsing, use one transaction for the count and page, then pin a dataset
revision for consistent page boundaries across requests. For very large
downloads, check the row count. Interrupted CSV files can look complete.

## Local Caddy and two users

Use this optional setup from the example project directory on macOS,
Windows or Linux. It leaves the usual server configuration in place.
Run this in a terminal where you can enter two **test-only** passwords.

```bash
python -m ionbus_flapi.setup_proxy --dev
```

Setup downloads the pinned Caddy archive for x86-64 or ARM64, verifies
its SHA-256 digest and extracts the executable. To use your own executable
on first setup, add `--caddy /path/to/caddy`. On Windows check that the folder ACL
limits access to your account. The prompts create `bob`
and `george`. Only password hashes are saved. To reset one password or
add a user, run `python -m ionbus_flapi.setup_proxy --add-user bob` and
restart Caddy. Rerunning setup preserves the Caddyfile and existing users.

Start the backend in terminal one.

```bash
python app.py config/local_proxy.yaml
```

Start Caddy in terminal two from the same directory.

```bash
python -m ionbus_flapi.run_proxy
```

Use Ctrl-C to stop either process. Flapi listens on 127.0.0.1:5051.
Caddy listens locally on HTTPS port 8443. Change `app_type` in the
generated YAML to try a different installed backend.

### Verify HTTPS

The first launch generates a project-local certificate authority (CA).
It does not install trust. Test without modifying any trust settings
using curl (on Windows use `curl.exe`). Substitute your configured
prefix if it differs. Curl prompts for Bob's password.

```bash
curl --cacert .flapi-proxy/data/pki/authorities/local/root.crt -u bob https://localhost:8443/Example_Flapi/Grids/WhoAmI
```

For browser testing, trust **only your own** generated `root.crt` in a
test profile or the appropriate user certificate store. On macOS use
Keychain Access and the login keychain. On Windows use the current user's
Trusted Root Certification Authorities. On Linux use the browser's CA
manager when available. Trusting a CA allows it to authenticate other sites
too. Remove it when finished. Keep the whole `.flapi-proxy` directory
private, especially the CA key, password hashes and shared secret. Do not
copy it between projects or commit it.

### Compare Bob and George

1. Open [Who am I?](https://localhost:8443/Example_Flapi/Grids/WhoAmI)
   as `bob`. In a second Safari profile or separate browser sign in as
   `george`. Check the username and HTTPS address in each window.
2. Open [Personal positions](https://localhost:8443/Example_Flapi/Grids/PersonalGrid).
   Bob receives AAPL and MSFT. George receives IBM and AMZN. Other users
   receive no rows. See [identity.py](Grids/identity.py) for the server-side
   access check.
3. Open [Personal settings](https://localhost:8443/Example_Flapi/Grids/PersonalSettings).
   Change a filter and column width and reload. Settings are local to a
   browser profile and scoped to the verified account. They do not follow
   the account to a different device. Basic authentication can cache a
   login until the browser session ends.
4. Try [Background reports](https://localhost:8443/Example_Flapi/LiveData/reports).
   Copy Bob's progress URL into George's session. It should be unavailable.

Separate storage keys prevent accidental reuse. Anyone with access to
the same browser profile can inspect local storage. Use **Reset Settings**
on each grid before leaving a shared computer, or clear site data for
localhost. Omit filters from saved preferences for sensitive data.

## Shared positions

Use the [two-user setup](#local-caddy-and-two-users). Open
[Shared positions](https://localhost:8443/Example_Flapi/Grids/SharedPositions)
as Bob and George in separate browser profiles. Start in **memory / Save**.
Restart the application to reset this store.

1. In George's window change AAPL Quantity from 100 to 200 and press Enter.
   Leave it unsaved. In Bob's window change the same cell to 150 and save.
2. George still sees 200 in the grid. Below it he sees the original 100,
   his draft and Bob's 150. The status verifies the committed data at
   revision 1. Click **Save** as George to see the conflict.
3. **Retry** submits George's 200 against Bob's 150. Both windows show
   two activity entries, one per save. **Use latest** instead accepts
   Bob's value. **Cancel** discards all remaining local edits.
4. Try simultaneous edits to Quantity and Target on the same row. Both
   saves succeed because they check separate cell revisions.
5. Switch both windows to **memory / auto**. Press Enter after editing
   a quantity. Try 150.3 to see a whole number come back. Ties
   round to the nearest even number, so 150.5 becomes 150 and 151.5 becomes 152. Edit IBM to
   see a private rejection. The other viewer receives no activity for it.
6. Switch both to **disk / Save**, edit, save and restart Flapi. The
   positions and their latest changes survive in
   `.flapi-cache/positions.sqlite3` under the project, or in
   `example_cache_dir` if configured. Keep that directory private.

[collaborative.py](Grids/collaborative.py) registers the page and save
handler. It shares simulated data with the viewers. Only verified
`bob` and `george` may edit AAPL and MSFT. Replace the grant in
`Positions.commit` and restrict access to the page and stream for your
own audience. The application owns the audit log and its retention.
Both stores use SQLite, one in memory and one on disk. Each cell save
and its activity record commit together. Multiple cells save individually,
so one denial does not undo other accepted cells.

The example uses one server process. Separate workers would need a
shared publisher and coordinated snapshots even with shared storage.
The activity list shows the last 50 changes, including repeat edits to
the same cell, even after reloading. Each save sends a transaction ID.
A matching live event confirms the save if its HTTP reply is lost.
An edit from another tab or an earlier draft cannot confirm a new draft.
A frozen stream requires a reload. Copy any drafts you want to keep first.

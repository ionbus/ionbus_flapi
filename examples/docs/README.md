# Explore the Flapi example server

**You're reading a Markdown file served by Flapi.** We saved
[the original Markdown](../../static/docs/README.md) in
`static/docs/README.md`. Flapi renders it at `/markdown/docs/README.md`
under the server prefix. No Python endpoint is needed.

## Call the server from Python

[Try the API walkthrough](api.md) to check your connection, choose an
authentication method and load five orders into pandas. Run the notebook
in `APIs/client.ipynb` from your example project.

## Watch a daily job resume

Open [Daily positions](../../DailyData/positions). Positions arrive at 03:00,
prices at 04:00 and valuations at 05:00 New York time. Restart at 07:00 and
look for **Warm cache**. The earlier process already did the work. Quotes
refresh separately every five minutes. Reload the page to see the latest.
The [opening prices page](../../LiveData/opening) shows a simpler single-file cache.

## Render Markdown from Python

Open the [Markdown example](../../Layout/Markdown_Endpoint) and expand
**View Markdown source** below the position report. Compare the table in
the report with the lines of Markdown that produced it.

This guide lives in a file. The report comes from `markdown_endpoint()`
in `Layout/endpoints.py`. That function passes a Python string to
`MarkdownComponent` and includes it in a `FlapiPage`. You can build the
string from data each time someone opens the page. For example:

```python
from ionbus_flapi import FlapiPage, MarkdownComponent

def position_report():
    quantity, price = 100, 185
    text = f"Market value: **${quantity * price:,.2f}**"
    return FlapiPage("Positions", [MarkdownComponent(text=text)], theme_toggle=True)
```

This displays “Market value: **$18,500.00**”. The example also uses an
`HtmlComponent` to put a copy of the original text inside a collapsible
`<details>` element. Both pages follow the same light and dark themes.

## Three things to try

| Open | Try this |
| --- | --- |
| [Freeze panes](../../Grids/FreezePanes) | Scroll down and sideways. The column headings and row labels stay visible. |
| [Option suggestions](../../Forms/OptionSuggestions) | Choose different tickers for the call and the put. Change one ticker and watch which suggestions change. |
| [Live portfolio](../../LiveData/dashboard) | Pause the display for a few updates, then resume and check the chart for gaps. |

Each section on the [homepage](../../) links to its `endpoints.py` on
GitHub. Choose the numbered link for the tagged release or **main** for
the latest code. A development checkout may include changes since the tag.

## Publish a page of your own

1. Create `static/docs/notes.md` in the server directory.
2. Paste the sample below and save it.
3. Open `markdown/docs/notes.md` under the same server prefix. Edit the
   file and refresh the page to see your changes.

```markdown
# My notes

- [Back to the example guide](README.md)
- [Try a different theme](themes.md)
```

The [theme guide](themes.md) shows how to include an image with a relative
path. Flapi serves the image from the same static directory.

[Return to the example homepage](../../)

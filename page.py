"""flapi/page.py

FlapiPage class for building HTML pages with components.
"""

from __future__ import annotations

from textwrap import dedent
from typing import Any

from ionbus_flapi.components.layout import (
    component_factory,
    component_ready_js,
)
from ionbus_flapi.components.text import MarkdownComponent, markdown_style
from ionbus_flapi.config import get_config
from ionbus_flapi.request import get_request_context
from ionbus_flapi.routing import (
    get_example_sources,
    get_url_dict,
    prepare_asset_url,
    prepare_url,
)
from ionbus_utils.logging_utils import logger

# Default CSS classes for pages
DEFAULT_CSS = {
    ".redcell": {"color": "red !important"},
    ".greencell": {"color": "green !important"},
    ".totalcell": {"font-weight": "bold"},
    ".grid-container": {
        "display": "grid",
        "gap": "10px",
    },
    ".flex-container-row": {
        "display": "flex",
        "flex-direction": "row",
        "gap": "10px",
    },
    ".flex-container-column": {
        "display": "flex",
        "flex-direction": "column",
        "gap": "10px",
    },
}


def _css_style(class_rules: dict[str, dict[str, Any]]) -> str:
    """Render a dictionary of CSS class rules as CSS code."""
    ret_string = '\n<style type="text/css">\n'
    for name, rules in class_rules.items():
        ret_string += f"    {name} {{\n"
        for key, value in rules.items():
            ret_string += f"        {key}: {value};\n"
        ret_string += "    }\n"
    ret_string += "</style>\n"
    return ret_string


def _jump_to_dropdown() -> str:
    """Return HTML for a dropdown listing all registered routes."""
    html = """<script language="JavaScript">
        function goto(form) {
            var index = form.select.selectedIndex;
            if (form.select.options[index].value != "0") {
                window.top.location.href = form.select.options[index].value;
            }
        }
    </script>\n"""

    options = f'<option value="{prepare_url("/")}">Table of Contents</option>\n'
    for name, url in get_url_dict().items():
        if url:
            display_name = "&nbsp;" * 4 + name
        else:
            display_name = name
        options += f'<option value="{url}">{display_name}</option>\n'

    html += f"""<form name="jumpForm">
        <select name="select" onchange="goto(this.form)">
            <option value="">Jump to related page</option>
            {options}
        </select>
    </form>\n"""
    return html


def _theme_toggle_button(theme: str) -> str:
    """Return HTML for a theme toggle button that cycles themes."""
    theme_js = """
    <script>
    function cycleTheme() {
        const themes = ['system', 'light', 'dark'];
        const currentTheme = document.cookie
            .split('; ')
            .find(row => row.startsWith('flapi_theme='))
            ?.split('=')[1] || 'system';
        const currentIndex = themes.indexOf(currentTheme);
        const nextTheme = themes[(currentIndex + 1) % themes.length];

        // Set cookie with 10 year expiry
        const expires = new Date();
        expires.setFullYear(expires.getFullYear() + 10);
        document.cookie = `flapi_theme=${nextTheme};expires=` +
            `${expires.toUTCString()};path=/`;

        // Reload to apply theme
        location.reload();
    }
    </script>
    """
    return f"""
    {theme_js}
    <div style="position: absolute; right: 10px; top: 10px;">
        <div id="themeDiv">
            <span>Theme: </span>
            <img src="{prepare_url(f'/static/assets/{theme}-mode.svg')}"
                class="icon" id="themeButton" onclick="cycleTheme()"
                title="Click to cycle: system -> light -> dark" />
        </div>
    </div>
    """


_GRID_STARTUP = """
    const pendingGrids = [];
    function flapiGrid(id, required, serverPaged, initialize) {
        const host = document.getElementById(id);
        if (!host) throw Error("Missing grid container: " + id);
        const measurable = () => host.offsetWidth > 0 && host.offsetHeight > 0;
        host.flapiPaged = serverPaged;
        function start() {
            try {
                initialize();
                host.flapiReady = true;
            } catch (error) {
                host.flapiFailed = true;
                throw error;
            }
        }
        host.flapiReady = false;
        if (measurable()) {
            start();
            return;
        }

        // Hidden tabs may be revealed independently. Recheck at the moment
        // of construction and stop observing before jqWidgets changes layout.
        const ready = new Promise((resolve, reject) => {
            let observer;
            let started = false;
            function attempt() {
                if (started) return;
                if (!measurable()) {
                    if (!observer) setTimeout(attempt, 100);
                    return;
                }
                started = true;
                observer?.disconnect();
                try {
                    start();
                    resolve();
                } catch (error) {
                    reject(error);
                }
            }
            if (window.ResizeObserver) {
                observer = new ResizeObserver(attempt);
                observer.observe(host, {box: "border-box"});
            } else {
                attempt();
            }
        });
        if (required) pendingGrids.push(ready);
        else ready.catch(error => console.error("Grid setup failed", id, error));
    }
"""


def _stream_startup(script: str, needs_grid: bool) -> str:
    """Report setup failures that happen before the stream watchdog starts."""
    grid_check = ""
    if needs_grid:
        grid_check = """
            if (!window.jQuery) throw new Error("jQuery did not load");
            if (!window.jQuery.jqx?.dataAdapter) {
                throw new Error("jqWidgets did not load");
            }
        """
    return f"""
    <script>
    document.addEventListener("DOMContentLoaded", async function () {{
        try {{
            {grid_check}
            {script}
        }} catch (error) {{
            console.error("Flapi live page failed to start", error);
            document.getElementById("streamStatus").textContent =
                "Could not start live updates: " + (error.message || error);
            const pause = document.getElementById("pauseStream");
            if (pause) pause.disabled = true;
            const retry = document.getElementById("reloadStream");
            retry.hidden = false;
            retry.onclick = () => location.reload();
        }}
    }}, {{ once: true }});
    </script>
    """


class FlapiPage:
    """Container for building HTML pages with components.

    Args:
        intro_markdown: Trusted Markdown shown below the heading, before controls.
        title: The page title (shown in browser tab and as h1).
        objects: List of content items (strings, components, etc.).
        css: Additional CSS class definitions.
        theme_toggle: Whether to show the theme toggle button.
        refresh_in_seconds: Auto-refresh interval (0 to disable).
        include_jquery: Whether to include jQuery headers.
        include_plotly: Whether to include Plotly headers.
        stream: Tuple of (EventStreamManager, ticker) for SSE streaming.
            When provided, automatically adds pause button and streaming JS.
    """

    def __init__(
        self,
        title: str = "",
        objects: list | None = None,
        css: dict | None = None,
        theme_toggle: bool = False,
        refresh_in_seconds: int = 0,
        include_jquery: bool = True,
        include_plotly: bool = True,
        stream: tuple | None = None,
        *,
        intro_markdown: str = "",
    ):
        self.title = title
        self.intro_markdown = dedent(intro_markdown).strip()
        self.objects = objects or []
        self.css = css or {}
        self.theme_toggle = theme_toggle
        self.refresh_in_seconds = refresh_in_seconds
        self.include_jquery = include_jquery
        self.include_plotly = include_plotly
        self.stream = stream  # (EventStreamManager, ticker) tuple
        self._theme = "system"
        self.markdown_css = False
        self.jqx_headers = False  # Set by components that need JQX

    def add(self, obj: Any) -> None:
        """Add a content object to the page."""
        if obj is not None and obj != "":
            self.objects.append(obj)

    def add_many(self, objects: list | None) -> None:
        """Add multiple content objects to the page."""
        if objects:
            for obj in objects:
                self.add(obj)

    def _get_headers(self) -> str:
        """Generate HTML headers (CSS, JS includes)."""
        headers = ""

        local = get_config("_asset_versions")
        if self.include_jquery:
            jquery = (
                prepare_asset_url("jquery", "jquery.min.js")
                if local
                else (
                    "https://ajax.googleapis.com/ajax/libs/"
                    "jquery/3.6.0/jquery.min.js"
                )
            )
            headers += f"""
            <script src="{jquery}"></script>
            """

        # Only older configurations use unversioned local library paths.
        legacy = get_config("asset_source") is None
        if self.include_plotly:
            plotly_local = legacy and get_config("plotly_local", True)
            plotly_version = (
                get_config("plotly_version", "3.3.1") if legacy else "3.3.1"
            )
            if local or plotly_local:
                plotly_js = (
                    prepare_asset_url("plotly", "plotly.min.js") if local
                    else prepare_url(
                        f"/static/plotly/plotly-{plotly_version}.min.js"
                    )
                )
                headers += f"""
            <script src="{plotly_js}" charset="utf-8"></script>
            """
            else:
                headers += f"""
            <script src="https://cdn.plot.ly/plotly-{plotly_version}.min.js" charset="utf-8"></script>
            """

        # JQX widgets (for grids)
        if self.jqx_headers:
            jqx_local = legacy and get_config("jqx_local", True)
            if local or jqx_local:
                def jqx_url(filename: str) -> str:
                    if local:
                        return prepare_asset_url("jqwidgets", filename)
                    return prepare_url(f"/static/jqwidgets/{filename}")

                jqx_base_css = jqx_url("styles/jqx.base.css")
                jqx_all_js = jqx_url("jqx-all.js")
                jqx_theme_css = jqx_url("styles/jqx.metrodark.css")
                headers += f"""
            <link rel="stylesheet" href="{jqx_base_css}" type="text/css" />
            <script type="text/javascript" src="{jqx_all_js}"></script>
            <link rel="stylesheet" href="{jqx_theme_css}" type="text/css" />
            """
            else:
                headers += """
            <link rel="stylesheet" href="https://jqwidgets.com/public/jqwidgets/styles/jqx.base.css" type="text/css" />
            <script type="text/javascript" src="https://jqwidgets.com/public/jqwidgets/jqx-all.js"></script>
            """
            # Add renderAggregates function for grid aggregates
            headers += """
            <script type="text/javascript">
            function renderAggregates(aggregates) {
                let value = aggregates.sum;
                if (value === undefined) {
                    value = '0';
                }
                if (Number(value.replace(/,/g, '')) < 0){
                    return `<div class="redcell totalcell"
                        style="position: relative; margin: 4px;
                        overflow: hidden;">` + value + `</div>`;
                }
                else{
                    return `<div class="totalcell"
                        style="position: relative; margin: 4px;
                        overflow: hidden;">` + value + `</div>`;
                }
            }
            </script>
            """

        return headers

    def _get_css(self) -> str:
        """Generate CSS styles."""
        all_css = DEFAULT_CSS.copy()
        all_css.update(self.css)
        return _css_style(all_css)

    def _get_refresh_script(self) -> str:
        """Generate auto-refresh JavaScript if enabled."""
        if not self.refresh_in_seconds:
            return ""

        return f"""
        <script type="text/javascript">
            var pause = false;
            var count = {self.refresh_in_seconds};

            setInterval(function() {{
                if (!pause) {{
                    count--;
                    if (count < 0) {{
                        location.reload();
                        return;
                    }}
                    document.getElementById('timer').innerHTML = count;
                }}
            }}, 1000);

            document.getElementById('pause').addEventListener('click', function() {{
                pause = !pause;
            }});
        </script>
        <button id="pause">Pause/Resume</button>
        Seconds to reload: <span id="timer">{self.refresh_in_seconds}</span>
        <p>
        """

    def _render_object(self, obj: Any) -> str:
        """Render a single object to HTML."""
        # If it's a string, return as-is
        if isinstance(obj, str):
            return obj

        # If it has __str__, use that
        if hasattr(obj, "__str__"):
            return str(obj)

        # Otherwise convert to string
        return str(obj)

    def _prepare_components(self) -> None:
        """Prepare components by converting objects and setting requirements."""
        # Convert all objects to components using component_factory
        converted = []
        for i, obj in enumerate(self.objects):
            if obj is None:
                continue
            try:
                component = component_factory(self, obj, i)
                converted.append(component)
            except RuntimeError:
                # If component_factory can't handle it, keep as-is
                converted.append(obj)
        self.objects = converted

        # Now set page references and requirements
        for obj in self.objects:
            if obj is None:
                continue
            # Set page reference on component
            if hasattr(obj, "page"):
                obj.page = self
            # Call set_requirements to let component set page-level needs
            if hasattr(obj, "set_requirements"):
                obj.set_requirements()

    def _get_document_ready_js(self) -> str:
        """Collect document ready JavaScript from all components."""
        js_parts = []
        for obj in self.objects:
            if obj is None:
                continue
            if hasattr(obj, "get_document_ready_js"):
                js = component_ready_js(obj)
                if js:
                    js_parts.append(js)

        if self.jqx_headers:
            js_parts.insert(0, _GRID_STARTUP)
            if self.stream:
                js_parts.append("""
                if (pendingGrids.length) {
                    document.getElementById("streamStatus").textContent =
                        "Waiting for grid layout…";
                }
                """)
                js_parts.append(
                    "if (pendingGrids.length) await Promise.all(pendingGrids);"
                )

        # Do not open EventSource until every target grid has finished setup.
        if self.stream:
            esm, ticker = self.stream
            stream_address = esm.get_stream_address(ticker)
            stream_js = esm.javascript(stream_address)
            js_parts.append(stream_js)

        if not js_parts:
            return ""
        all_js = "\n".join(js_parts)
        if self.stream:
            return _stream_startup(all_js, self.jqx_headers)
        return f"""
        <script type="text/javascript">
            $(document).ready(function() {{
                {all_js}
            }});
        </script>
        """

    def _get_body(self) -> str:
        """Generate HTML body content."""
        body = ""
        for obj in self.objects:
            body += self._render_object(obj)
        return body

    def __str__(self) -> str:
        """Generate the full HTML page."""
        # Get theme from request context if available
        try:
            request = get_request_context()
            self._theme = request.theme
        except Exception:
            request = None
            self._theme = "system"

        intro = ""
        if self.intro_markdown:
            self.markdown_css = True
            intro = MarkdownComponent(text=self.intro_markdown).get_html()
        sources = get_example_sources()
        if sources and request:
            intro += sources.page_intro(request.base_path, summary=not intro)

        # Prepare components (set page refs, collect requirements)
        self._prepare_components()

        base_css = f"""
            <link rel="stylesheet" type="text/css"
                href="{prepare_url('/static/base.css')}">
        """

        theme_css = f"""
            <link id="flapiTheme" rel="stylesheet"
                href="{prepare_url(f'/static/themes/{self._theme}.css')}"
                type="text/css" />
        """

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta http-equiv="no-cache">
    <meta http-equiv="Cache-Control" content="no-cache">
    <title>{self.title}</title>
    {base_css}
    {theme_css}
    {self._get_headers()}
    {markdown_style(self._theme) if self.markdown_css else ""}
    {self._get_css()}
</head>
<body>
    {_jump_to_dropdown()}
    <h1>{self.title}</h1>
    {intro}
    {self._get_refresh_script()}
    {self.stream[0].html() if self.stream else ""}
    {self._get_body()}
    {self._get_document_ready_js()}
    {_theme_toggle_button(self._theme) if self.theme_toggle else ""}
</body>
</html>
"""
        return html

    def encode(self, encoding: str = "utf-8", errors: str = "strict") -> bytes:
        """Encode the page to bytes."""
        return self.__str__().encode(encoding, errors)


class FlapiForwardPage(FlapiPage):
    """A page that redirects to another URL."""

    def __init__(self, forward_address: str):
        super().__init__("")
        self.forward_address = forward_address

    def __str__(self) -> str:
        logger.info(f"Redirecting to {self.forward_address}")
        return f"""<!DOCTYPE html>
<html>
<head>
    <meta http-equiv="refresh" content="0; url={self.forward_address}" />
</head>
<body>
    <p>Redirecting to <a href="{self.forward_address}">{self.forward_address}</a></p>
</body>
</html>
"""

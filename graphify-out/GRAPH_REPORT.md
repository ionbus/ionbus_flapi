# Graph Report - ionbus_flapi  (2026-11-28)

## Corpus Check
- Corpus is ~25,793 words - fits in a single context window. You may not need a graph.

## Summary
- 945 nodes · 1544 edges · 68 communities (65 shown, 3 thin omitted)
- Extraction: 81% EXTRACTED · 19% INFERRED · 0% AMBIGUOUS · INFERRED: 293 edges (avg confidence: 0.87)
- Token cost: unavailable (the document extraction agent did not expose usage)

## Community Hubs (Navigation)
- Dataframe Hooks
- Event Stream Management
- Form Components
- Base and Dash Components
- Shutdown and Framework Guides
- Page Composition
- Project Setup
- Release Build Pipeline
- Component Module Imports
- HTTP Request Handling
- App Routes and Serving
- Flapi App Initialization
- Endpoint Execution
- Container Components
- Markdown Rendering
- Response Types
- Access Error Responses
- Configuration Management
- Page Module Imports
- URL Preparation
- URL Registration
- Component Factory
- Iframe Components
- Response Tests
- Endpoint Registration
- Routing Providers
- Route Preparation
- Not Found Handlers
- Forward Pages
- Endpoint Response Conversion
- Plotly Components
- Image Components
- Configuration Enums
- Request Tests
- Page Rendering Internals
- Endpoint Wrappers
- Request Context
- Banner Helpers
- Column Containers
- Dash Endpoint Routing
- Package Imports
- Request Provider Types
- Framework Errors
- Routing Provider Interface
- Page Component Assembly
- Jump Dropdown
- Authentication Errors
- FastAPI App Handling
- Application Name
- HTML Components
- CSS Style Generation
- Dictionary Lookup Utility
- Error Page Rendering
- Flask App Setup
- Base Module Imports
- Theme Toggle
- FastAPI Flask Integration
- App Type Tests
- Component Exports
- Proxy Context Verification
- Request Provider Tests
- Event Stream Imports
- Request Attribute Lookup
- Proxy Request Verification
- Initialization Tests
- Conda Package Dependencies
- Test Package
- Package Metadata

## God Nodes (most connected - your core abstractions)
1. `FlapiPage` - 54 edges
2. `ClickHook` - 30 edges
3. `BaseComponent` - 28 edges
4. `HTTPRequest` - 23 edges
5. `prepare_url()` - 23 edges
6. `FrameComponent` - 18 edges
7. `FormComponent` - 18 edges
8. `EventStreamManager` - 18 edges
9. `HtmlComponent` - 17 edges
10. `FormElement` - 17 edges

## Surprising Connections (you probably didn't know these)
- `FlapiPage` --references--> `FlapiPage`  [EXTRACTED]
  readme.md → page.py
- `Request context` --references--> `get_request_context()`  [EXTRACTED]
  readme_ai.md → request.py
- `Automatic type conversion` --references--> `HtmlComponent`  [EXTRACTED]
  readme.md → components/base.py
- `Automatic type conversion` --references--> `FrameComponent`  [EXTRACTED]
  readme.md → components/dataframe.py
- `Server-Sent Events streaming` --references--> `EventStreamManager`  [EXTRACTED]
  readme.md → event_stream.py

## Import Cycles
- None detected.

## Communities (68 total, 3 thin omitted)

### Community 0 - "Dataframe Hooks"
Cohesion: 0.06
Nodes (31): cleanup_frame_values_for_js(), ClickHook, FrameComponent, get_javascript_aggregation(), guess_width_for_column(), _normalize_column_hooks(), Any, Converts a Python variable to a JSON-safe value. (+23 more)

### Community 1 - "Event Stream Management"
Cohesion: 0.05
Nodes (26): EventStream, EventStreamManager, EventStreamTypes, Any, Manages a queue of events for a single client connection., Add an event to the queue. Returns False if stream is dead., Generator that yields events from the queue., Types of EventStreams for different update targets. (+18 more)

### Community 2 - "Form Components"
Cohesion: 0.07
Nodes (25): FormComponent, FormElement, Any, HTML to end form element., HTML form element. At least one of `box`, `calendar`, `checkbox`, `section`,…, Returns javascript to run when the document is ready., Returns javascript for a save without a reload., Returns true if this is a javascript form. (+17 more)

### Community 3 - "Base and Dash Components"
Cohesion: 0.06
Nodes (23): BaseComponent, DashComponent, setter, Dash app embed component., Base component for building HTML content. Components are objects that can…, Sets name from integer or string., Returns JavaScript to run when document is ready., Returns HTML content. (+15 more)

### Community 4 - "Shutdown and Framework Guides"
Cohesion: 0.07
Nodes (29): Event, Cache cleanup on shutdown, Flapi AI assistant guide (CharlesGram16), Non-interactive matplotlib backend, Top-level public imports, Flapi AI assistant guide, Top-level public imports, Request context (+21 more)

### Community 5 - "Page Composition"
Cohesion: 0.11
Nodes (14): FlapiPage, Container for building HTML pages with components. Args: title: The page title…, Test __str__ generates valid HTML., Test that base CSS is included., Test that theme CSS is included., Test encode to bytes., Test theme toggle button., Tests for FlapiPage class. (+6 more)

### Community 6 - "Project Setup"
Cohesion: 0.10
Nodes (23): argparse, os, Path, pathlib, re, get_release_tag(), create_directory(), create_file() (+15 more)

### Community 7 - "Release Build Pipeline"
Cohesion: 0.24
Nodes (22): all_release(), build_conda_artifacts(), build_pip_artifacts(), build_release(), cleanup_conda_artifacts(), cleanup_pip_artifacts(), ensure_release_context(), get_anaconda_exe() (+14 more)

### Community 8 - "Component Module Imports"
Cohesion: 0.14
Nodes (15): flapi/components/dataframe.py DataFrame component for displaying data as JQX…, flapi/components/form.py Form components for building HTML forms., flapi/components/layout.py Layout components for organizing content., flapi/components/text.py Text-based components for displaying markdown and…, dataclasses, datetime, html, ionbus_flapi_components_base (+7 more)

### Community 9 - "HTTP Request Handling"
Cohesion: 0.15
Nodes (12): HTTPRequest, Generate HTTPRequest from a FastAPI Request object., Get the request username from headers., Get username from headers, or Windows username as fallback. Returns None on…, A generic Request object for Flask or FastAPI requests. Enable…, Initialize an empty HTTPRequest., Generate HTTPRequest from Flask's context-managed request., Tests for HTTPRequest class. (+4 more)

### Community 10 - "App Routes and Serving"
Cohesion: 0.12
Nodes (16): _index_page(), flapi/app.py Core Flapi classes including FlapiApp and initialization functions., Begin serving this application., Begin serving this application., Generate the index/home page listing all endpoints., Register the index and other core routes., Serve the current initialized Flapi app., _register_core_routes() (+8 more)

### Community 11 - "Flapi App Initialization"
Cohesion: 0.15
Nodes (15): FlapiApp, get_flapi(), initialize(), Get the FlapiApp instance set up via initialize()., Initialize a FlapiApp based on configuration settings. Args: config: Either a…, Abstract base class for a Flapi App instance. Provides method stubs that should…, get_config(), Get the value of a server configuration option. Args: field: The configuration… (+7 more)

### Community 12 - "Endpoint Execution"
Cohesion: 0.16
Nodes (9): Endpoint, Base class for HTTP Endpoints defined by FlapiApp., Tests for Endpoint base class., Test __call__ returns function result., Test __call__ handles None return., Test __call__ handles exceptions., Test JSON error response format., TestEndpoint (+1 more)

### Community 13 - "Container Components"
Cohesion: 0.12
Nodes (11): Container, setter, A component that contains other components., Returns combined JavaScript from all components., Returns combined HTML from all components., Sets requirements for all components., Tests for flapi/components., Tests for Container class. (+3 more)

### Community 14 - "Markdown Rendering"
Cohesion: 0.11
Nodes (13): markdown_endpoint(), MarkdownComponent, Any, Return HTML for the Markdown component., Process markdown links for proper URL handling., Endpoint to serve markdown content. Query parameters: - filename: Path to the…, Registers the markdown endpoint at `/markdown`., Markdown text component. Renders markdown content to HTML with support for: -… (+5 more)

### Community 15 - "Response Types"
Cohesion: 0.14
Nodes (11): Response, EventStreamResponse, flapi/response.py Specialized Response classes and endpoint wrappers for…, Response that keeps connection open and yields data. See EventStreamManager for…, Response that redirects to a different address., RedirectResponse, socket, starlette_responses (+3 more)

### Community 16 - "Access Error Responses"
Cohesion: 0.12
Nodes (12): BadAccessError, error_page(), Exception, RuntimeError, Return HTML for displaying an error in a nice format., Request did not come from a proxy server., Run endpoint_func, handle errors and return error page if needed., Return error response if endpoint crashed. (+4 more)

### Community 17 - "Configuration Management"
Cohesion: 0.16
Nodes (11): get_group_config(), Any, Set the config dict to be used globally. Do not call this function from outside…, Get configuration value for a specific endpoint group. Args: group: The…, set_config(), Tests for config functions., Test setting and getting config values., Test get_config returns default for missing keys. (+3 more)

### Community 18 - "Page Module Imports"
Cohesion: 0.15
Nodes (11): fixture, ionbus_flapi_config, ionbus_flapi_routing, ionbus_utils_logging_utils, flapi/page.py FlapiPage class for building HTML pages with components., pytest, Pytest fixtures for flapi tests., Return a sample configuration dictionary. (+3 more)

### Community 19 - "URL Preparation"
Cohesion: 0.17
Nodes (9): prepare_url(), Prepare a URL string for use with FlapiApp. This function should be used…, Tests for prepare_url function., Test absolute URL gets proxy prefix., Test absolute URL with trailing slash., Test relative URL stays unchanged., Test URL without prefix., Test with no proxy prefix in config. (+1 more)

### Community 20 - "URL Registration"
Cohesion: 0.17
Nodes (9): Wrapper for a registered URL with metadata. Keeps track of all registered…, URLreg, Test registration adds to endpoints dict., Test registration without group adds to root., Tests for URLreg class., Clear URLreg state before each test., Test basic URL registration., Test that duplicate addresses raise error. (+1 more)

### Community 21 - "Component Factory"
Cohesion: 0.20
Nodes (8): component_factory(), Any, Factory function to create appropriate component from object. Automatically…, Tests for component_factory function., Test component_factory with string input., Test component_factory with list input., Test component_factory with existing component., TestComponentFactory

### Community 22 - "Iframe Components"
Cohesion: 0.22
Nodes (6): IframeComponent, Named iframe component for use as a ClickHook target. The `frame_name`…, Tests for IframeComponent class., A quote in frame_name must NOT break out of the HTML attribute., `style` is intentionally NOT escaped — documented trusted input. This test…, TestIframeComponent

### Community 23 - "Response Tests"
Cohesion: 0.14
Nodes (9): ionbus_flapi_response, Tests for flapi/response.py., Tests for _get_any_from_dict helper., Test that first matching key is returned., Test returns None when no keys match., Tests for EventStreamResponse., Test initialization with stream function., TestEventStreamResponse (+1 more)

### Community 24 - "Endpoint Registration"
Cohesion: 0.18
Nodes (12): Endpoint registration, Any, Register the actual page via this server's app., Register an endpoint under a specific group., Register URL for an endpoint on this server. Args: group: The group prefix for…, Register a classic endpoint page on the server. The endpoint function should…, Register a JSON API endpoint. Args: group: The group prefix for the endpoint.…, Register a page via the underlying WSGI/ASGI application. This is useful when… (+4 more)

### Community 25 - "Routing Providers"
Cohesion: 0.15
Nodes (11): a2wsgi, abc, ionbus_utils_regex_utils, extract_variables_from_address(), FastAPIRoutingProvider, flapi/routing.py Contains routing functions for setting up API routes/pages on…, Handles routing through FastAPI ASGI application., Register a group of endpoints under a sub-url. Args: init_func: Should call… (+3 more)

### Community 26 - "Route Preparation"
Cohesion: 0.19
Nodes (8): prepare_route(), Generate a URL route from a group and name. Args: group: The endpoint group…, Tests for prepare_route function., Test route generation with group., Test route generation without group., Test that slashes are stripped from name., Test route generation with trailing slash., TestPrepareRoute

### Community 27 - "Not Found Handlers"
Cohesion: 0.20
Nodes (8): _not_found_handler(), Exception, Handle 404 errors with custom page., Simple 404 handler that returns HTML., Tests for _not_found_handler., Test that handler returns HTML., Test that handler includes home link., TestNotFoundHandler

### Community 28 - "Forward Pages"
Cohesion: 0.20
Nodes (7): FlapiForwardPage, Encode the page to bytes., A page that redirects to another URL., Tests for FlapiForwardPage class., Test redirect HTML generation., Test that redirect includes clickable link., TestFlapiForwardPage

### Community 29 - "Endpoint Response Conversion"
Cohesion: 0.20
Nodes (8): BaseEndpointResponse, Abstract base Endpoint Response. Gets caught by Endpoint and converted to…, Return the flask.Response version., Return the fastapi.Response version., Tests for BaseEndpointResponse., Test base class raises NotImplementedError., Test base class raises NotImplementedError., TestBaseEndpointResponse

### Community 30 - "Plotly Components"
Cohesion: 0.25
Nodes (5): PlotlyComponent, Any, Plotly chart component., Places a single plotly plot., Figure

### Community 31 - "Image Components"
Cohesion: 0.24
Nodes (7): ImageComponent, Image component that displays encoded images. Either encoded_image or…, Test that ImageComponent can't have both sources., Tests for ImageComponent class., Test ImageComponent with encoded image., Test that ImageComponent requires an image source., TestImageComponent

### Community 32 - "Configuration Enums"
Cohesion: 0.18
Nodes (8): FlapiEnum, flapi/config.py Functions for storing and managing server config. Also contains…, String values used in various places in Flapi., ionbus_utils_enumerate, StrEnum, Test that enum values are correct strings., Test that enum values behave as strings., TestFlapiEnum

### Community 33 - "Request Tests"
Cohesion: 0.18
Nodes (8): ionbus_flapi_request, Tests for flapi/request.py., Tests for request context functions., Test that NoContextError is raised when context not set., Tests for HTTPRequest __getattr__ behavior., Test that accessing undefined attrs raises AttributeError., TestHTTPRequestGetattr, TestRequestContext

### Community 34 - "Page Rendering Internals"
Cohesion: 0.18
Nodes (5): Generate HTML headers (CSS, JS includes)., Generate auto-refresh JavaScript if enabled., Prepare components by converting objects and setting requirements., Collect document ready JavaScript from all components., Generate the full HTML page.

### Community 35 - "Endpoint Wrappers"
Cohesion: 0.18
Nodes (10): FastAPIEndpoint, FlaskEndpoint, Endpoint wrapper for Flask servers., Endpoint wrapper for FastAPI servers., Wrap a Flask endpoint to setup Request object for each request., Wrap a FastAPI endpoint to setup Request object for each request., wrap_fastapi_func(), inner_func() (+2 more)

### Community 36 - "Request Context"
Cohesion: 0.22
Nodes (8): is_form_update(), Checks whether this is a form update (POST) or display (GET). If the request…, get_request_context(), Get the current request context, if available. Note: This function CAN ONLY be…, Set a cookie to be returned with the response. Use this to store state between…, set_cookie(), Handle JSON, str, BaseEndpointResponse -> Flask Response., Handle JSON, str, BaseEndpointResponse -> FastAPI Response.

### Community 37 - "Banner Helpers"
Cohesion: 0.20
Nodes (8): banner_html(), pop_banner_js(), Returns the JavaScript for the pop banner., Returns the HTML for a popup banner., Tests for banner helper functions., Test pop_banner_js function., Test banner_html function., TestBannerFunctions

### Community 38 - "Column Containers"
Cohesion: 0.24
Nodes (7): ColumnsContainer, A component that places other components in columns using CSS grid., Returns HTML with columns in a CSS grid layout., Tests for ColumnsContainer class., Test creating a ColumnsContainer., Test ColumnsContainer with custom column description., TestColumnsContainer

### Community 39 - "Dash Endpoint Routing"
Cohesion: 0.22
Nodes (7): Dash, Dash integration, FlaskRoutingProvider, Register an endpoint that starts up a Dash server., Handles routing through Flask WSGI application., Register an endpoint that displays a Dash page. Args: group: The group prefix…, register_dash_endpoint()

### Community 40 - "Package Imports"
Cohesion: 0.22
Nodes (8): flapi - A low-code framework for building web applications. Flapi (FastAPI Low-…, ionbus_flapi_app, ionbus_flapi_components, ionbus_flapi_errors, ionbus_flapi_event_stream, ionbus_flapi_shutdown, ionbus_flapi_version, Tests for flapi/app.py.

### Community 41 - "Request Provider Types"
Cohesion: 0.25
Nodes (8): contextvars, Enum, ionbus_utils_base_utils, ionbus_utils_group_utils, Request, flapi/request.py The HTTPRequest class and functions for managing request…, Enum for the provider type that filled this HTTPRequest., RequestProvider

### Community 42 - "Framework Errors"
Cohesion: 0.28
Nodes (8): FlapiError, NoContextError, NotInitializedError, RuntimeError, flapi/errors.py Error types used for clarity by different parts of Flapi., Base class for errors thrown by the Flapi package., Error raised when the FlapiApp is accessed before initialization., Error raised when Request Context is accessed outside an active request.

### Community 43 - "Routing Provider Interface"
Cohesion: 0.28
Nodes (6): InitializationError, Error raised when data initialization fails., Abstract class for handling routing. Subclasses implement server-specific…, Register URL and create URLreg entry., Create a RoutingProvider for the given app_type., RoutingProvider

### Community 44 - "Page Component Assembly"
Cohesion: 0.22
Nodes (5): Any, Add a content object to the page., Add multiple content objects to the page., Render a single object to HTML., Generate HTML body content.

### Community 45 - "Jump Dropdown"
Cohesion: 0.22
Nodes (7): _jump_to_dropdown(), Return HTML for a dropdown listing all registered routes., get_url_dict(), Return the nested dictionary of registered URLs., Tests for _jump_to_dropdown function., Test dropdown HTML generation., TestJumpToDropdown

### Community 46 - "Authentication Errors"
Cohesion: 0.28
Nodes (5): AuthenticationError, Request not properly authenticated., Test error page generation., Tests for AuthenticationError., TestAuthenticationError

### Community 47 - "FastAPI App Handling"
Cohesion: 0.25
Nodes (6): FastAPIFlapiApp, Any, Request, A FlapiApp running on the FastAPI library., Handle 404 errors with custom page., HTMLResponse

### Community 48 - "Application Name"
Cohesion: 0.25
Nodes (6): Begin serving this FlapiApp. Instead of configuring the server here, supply…, get_app_name(), Get the app name ("Flask" or "FastAPI"). Useful for displaying which underlying…, Tests for app name functions., Test setting and getting app name., TestAppName

### Community 49 - "HTML Components"
Cohesion: 0.32
Nodes (5): HtmlComponent, Tests for HtmlComponent class., Test creating an HtmlComponent., Test HtmlComponent with empty HTML., TestHtmlComponent

### Community 50 - "CSS Style Generation"
Cohesion: 0.29
Nodes (6): _css_style(), Render a dictionary of CSS class rules as CSS code., Tests for _css_style function., Test CSS generation from dict., Test with empty rules., TestCssStyle

### Community 51 - "Dictionary Lookup Utility"
Cohesion: 0.25
Nodes (5): Tests for _get_any_from_dict helper., Test that first matching key is returned., Test returns None when no keys match., Test with empty dictionary., TestGetAnyFromDict

### Community 52 - "Error Page Rendering"
Cohesion: 0.25
Nodes (5): Tests for error_page function., Test basic error page generation., Test error page with error string., Test error page with custom back URL., TestErrorPage

### Community 53 - "Flask App Setup"
Cohesion: 0.33
Nodes (4): FlaskFlapiApp, A FlapiApp running on the Flask library., Set the app name, usually "Flask" or "FastAPI". Do not call this function from…, set_app_name()

### Community 54 - "Base Module Imports"
Cohesion: 0.29
Nodes (6): base64, flapi/components/base.py Base component classes for building HTML content., ionbus_utils_general, plotly, plotly_graph_objects, plotly_io

### Community 55 - "Theme Toggle"
Cohesion: 0.29
Nodes (5): Return HTML for a theme toggle button that cycles themes., _theme_toggle_button(), Tests for _theme_toggle_button function., Test theme toggle button HTML., TestThemeToggleButton

### Community 56 - "FastAPI Flask Integration"
Cohesion: 0.33
Nodes (3): Return the underlying Flask or FastAPI application., FastAPI, Flask

### Community 57 - "App Type Tests"
Cohesion: 0.33
Nodes (4): Return the server type name., Tests for FlapiApp class., Test server_type returns NONE for base class., TestFlapiApp

### Community 58 - "Component Exports"
Cohesion: 0.33
Nodes (5): flapi/components/__init__.py UI components for building flapi pages., ionbus_flapi_components_dataframe, ionbus_flapi_components_form, ionbus_flapi_components_layout, ionbus_flapi_components_text

### Community 59 - "Proxy Context Verification"
Cohesion: 0.33
Nodes (5): Set the request context ContextVar. This should never be called outside of…, set_request_context(), Verify request came from reputable source, then run endpoint., _run_and_verify_proxy(), Test setting and getting request context.

### Community 60 - "Request Provider Tests"
Cohesion: 0.33
Nodes (4): Tests for RequestProvider enum., Test enum values exist., Test string representation., TestRequestProvider

### Community 61 - "Event Stream Imports"
Cohesion: 0.40
Nodes (4): flapi/event_stream.py Server-Sent Events (SSE) manager for real-time data…, json, queue, time

### Community 62 - "Request Attribute Lookup"
Cohesion: 0.40
Nodes (4): _get_any_from_dict(), Any, Get undefined attribute, with provider-specific error messages., Return first value found for any key in keys, or None.

### Community 63 - "Proxy Request Verification"
Cohesion: 0.40
Nodes (4): _get_any_from_dict(), Any, Verify request came through reverse proxy. Return username., Return first value found for any key in keys, or None.

### Community 64 - "Initialization Tests"
Cohesion: 0.50
Nodes (3): Tests for get_flapi function., Test that NotInitializedError is raised before init., TestGetFlapi

## Knowledge Gaps
- **4 isolated node(s):** `ionbus-flapi`, `ionbus-flapi Conda package`, `Runtime dependencies`, `Non-interactive matplotlib backend`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 436 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `FlapiPage` connect `Page Composition` to `Dataframe Hooks`, `Form Components`, `Base and Dash Components`, `Page Rendering Internals`, `Shutdown and Framework Guides`, `Column Containers`, `Page Component Assembly`, `Container Components`, `Markdown Rendering`, `HTML Components`, `Page Module Imports`, `Component Factory`, `Iframe Components`, `Forward Pages`, `Plotly Components`, `Image Components`?**
  _High betweenness centrality (0.171) - this node is a cross-community bridge._
- **Why does `prepare_url()` connect `URL Preparation` to `Event Stream Management`, `Page Rendering Internals`, `Shutdown and Framework Guides`, `Dash Endpoint Routing`, `App Routes and Serving`, `Flapi App Initialization`, `Jump Dropdown`, `Flask App Setup`, `Theme Toggle`, `Routing Providers`, `Route Preparation`, `Not Found Handlers`?**
  _High betweenness centrality (0.075) - this node is a cross-community bridge._
- **Why does `get_request_context()` connect `Request Context` to `Form Components`, `Page Rendering Internals`, `Shutdown and Framework Guides`, `HTTP Request Handling`, `App Routes and Serving`, `Framework Errors`, `Request Provider Types`, `Markdown Rendering`, `Proxy Context Verification`?**
  _High betweenness centrality (0.062) - this node is a cross-community bridge._
- **Are the 25 inferred relationships involving `FlapiPage` (e.g. with `BaseComponent` and `DashComponent`) actually correct?**
  _`FlapiPage` has 25 INFERRED edges - model-reasoned connections that need verification._
- **Are the 24 inferred relationships involving `ClickHook` (e.g. with `TestClickHook` and `.test_basic_construction()`) actually correct?**
  _`ClickHook` has 24 INFERRED edges - model-reasoned connections that need verification._
- **Are the 9 inferred relationships involving `BaseComponent` (e.g. with `FlapiPage` and `component_factory()`) actually correct?**
  _`BaseComponent` has 9 INFERRED edges - model-reasoned connections that need verification._
- **Are the 12 inferred relationships involving `HTTPRequest` (e.g. with `Endpoint` and `_run_and_verify_proxy()`) actually correct?**
  _`HTTPRequest` has 12 INFERRED edges - model-reasoned connections that need verification._
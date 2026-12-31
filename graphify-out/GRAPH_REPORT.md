# Graph Report - ionbus_flapi  (2026-12-31)

## Corpus Check
- 80 files · ~79,259 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1484 nodes · 2700 edges · 108 communities (71 shown, 37 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 262 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- reports.py
- dataframe.py
- spreadsheet.py
- Flapi - AI Assistant Guide
- workers.py
- Forms/endpoints.py
- LiveData/endpoints.py
- FlapiPage
- FormComponent
- daily.py
- Layout/endpoints.py
- setup_proxy.py
- example_project.py
- Dash/endpoints.py
- shutdown.py
- Grids/endpoints.py
- app.py
- EventStreamManager
- Flapi design notes
- routing.py
- .__str__
- response.py
- base.py
- BaseComponent
- Core Concepts
- file_host.py
- layout.py
- _run_and_verify_proxy
- Details
- FlapiApp
- request.py
- setup_project.py
- proxy.py
- MarkdownComponent
- collaborative.py
- Flapi examples
- subprocess
- .register_url
- HTTPRequest
- BaseEndpointResponse
- _DownloadBody
- examples/README.md
- verification.py
- watchStream
- example_sources.py
- AuthenticationError
- FlaskFlapiApp
- EventStream
- _css_style
- Endpoint
- InitializationError
- robyn_dash.py
- Plots/endpoints.py
- sharedEditor
- setup_assets.py
- Ionbus Flapi reference
- .custom_404_handler
- Deploy Flapi behind Caddy or Nginx
- ExampleSources
- pandas
- ionbus_flapi
- Backend packages
- _register
- RobynFlapiApp
- assets.py
- PagedFrameComponent
- NoContextError
- Real-Time Data Streaming
- EventStreamTypes
- ionbus_utils_logging_utils
- Explore the Flapi example server
- Grids/downloads.py
- Grids/paged.py
- gridEditor
- gridSettings
- FastAPIRoutingProvider
- text.py
- Dashboard
- Real-Time Data Streaming (SSE)
- prepare_url
- .serve
- pathlib
- live_plots_endpoint
- VerifiedPnL
- require_json_post
- FastAPIEndpoint
- RoutingProvider
- examples/app.py
- Call a Flapi API from Python
- gridDownloads
- Ionbus Flapi
- Setup Script
- create_static_files
- Themes
- Flapi development on Windows ARM64
- Build a server by hand
- is_shutting_down
- _get_any_from_dict
- RobynRoutingProvider
- load
- gridWorkbook

## God Nodes (most connected - your core abstractions)
1. `FlapiPage` - 79 edges
2. `FrameComponent` - 27 edges
3. `EventStreamManager` - 26 edges
4. `BaseComponent` - 21 edges
5. `Flapi - AI Assistant Guide` - 20 edges
6. `HTTPRequest` - 19 edges
7. `initialize()` - 18 edges
8. `Flapi examples` - 18 edges
9. `Flapi design notes` - 17 edges
10. `FormComponent` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Markdown` --references--> `MarkdownComponent`  [INFERRED]
  REFERENCE.md → components/text.py
- `Dynamic trees` --references--> `FrameComponent`  [INFERRED]
  REFERENCE.md → components/dataframe.py
- `FrameComponent` --references--> `FrameComponent`  [INFERRED]
  readme_ai.md → components/dataframe.py
- `How the views stay in sync` --references--> `FormComponent`  [INFERRED]
  examples/README.md → components/form.py
- `Components` --references--> `ImageComponent`  [INFERRED]
  REFERENCE.md → components/base.py

## Import Cycles
- None detected.

## Communities (108 total, 37 thin omitted)

### Community 0 - "reports.py"
Cohesion: 0.07
Nodes (22): owner(), register(), download(), lookup(), result(), status(), submit(), report() (+14 more)

### Community 1 - "dataframe.py"
Cohesion: 0.07
Nodes (13): cleanup_frame_values_for_js(), ClickHook, FrameComponent, get_javascript_aggregation(), guess_width_for_column(), _normalize_column_hooks(), _settings_names(), _validate_hooks() (+5 more)

### Community 2 - "spreadsheet.py"
Cohesion: 0.07
Nodes (13): FlapiEnum, get_config(), get_group_config(), _initializing_config(), set_app_name(), set_config(), Server-side pagination, append_xlsx_row() (+5 more)

### Community 3 - "Flapi - AI Assistant Guide"
Cohesion: 0.06
Nodes (36): API Endpoints, Auto-Refresh, Bundled example code, ColumnsContainer, Common Patterns, Component Reference, Conditional Content, Configuration (+28 more)

### Community 4 - "workers.py"
Cohesion: 0.09
Nodes (8): _current_workers(), _module_context(), module_workers(), ModuleWorkers, _start_data(), refresh(), run(), schedule()

### Community 5 - "Forms/endpoints.py"
Cohesion: 0.10
Nodes (17): account_report(), actual_chat_js_form(), ai_chat_emulator(), chat_function(), compare_options(), _contracts(), fake_chat_form(), form_only_submit() (+9 more)

### Community 6 - "LiveData/endpoints.py"
Cohesion: 0.10
Nodes (15): dynamic_tree(), initialize(), l2_book_endpoint(), live_prices_endpoint(), live_tree_endpoint(), _on_subscribe(), _on_unsubscribe(), _plot_updates() (+7 more)

### Community 7 - "FlapiPage"
Cohesion: 0.10
Nodes (7): ColumnsContainer, component_factory(), component_ready_js(), Container, FlapiForwardPage, FlapiPage, Tutorials and forms

### Community 8 - "FormComponent"
Cohesion: 0.12
Nodes (3): FormComponent, FormElement, is_form_update()

### Community 9 - "daily.py"
Cohesion: 0.12
Nodes (9): build(), DailyData, restore(), schedule(), Snapshot, initialize(), initialize_data(), positions() (+1 more)

### Community 10 - "Layout/endpoints.py"
Cohesion: 0.13
Nodes (11): _cleanup_layout_cache(), click_target_endpoint(), clickhooks_endpoint(), complicated_layout_endpoint(), _fake_history(), initialize(), markdown_endpoint(), simple_layout_endpoint() (+3 more)

### Community 11 - "setup_proxy.py"
Cohesion: 0.17
Nodes (9): main(), prepare(), download(), executable(), _local_config(), main(), platform_key(), prepare() (+1 more)

### Community 12 - "example_project.py"
Cohesion: 0.16
Nodes (11): _action(), _apply(), _bundle(), _check_path(), _check_writable(), create_example(), _digest(), _publish() (+3 more)

### Community 13 - "Dash/endpoints.py"
Cohesion: 0.12
Nodes (9): create_date_range_slider(), dash_app1_set_callbacks(), update_output(), date_to_epoch_days(), epoch_days_to_date(), flask_dash(), initialize(), interesting_dates() (+1 more)

### Community 14 - "shutdown.py"
Cohesion: 0.11
Nodes (9): begin_shutdown(), _get_client_addr(), get_shutdown_event(), request_shutdown(), _run_shutdown_callbacks(), shutdown_endpoint(), shutdown_lifecycle(), coordinate() (+1 more)

### Community 15 - "Grids/endpoints.py"
Cohesion: 0.12
Nodes (10): color_grid_endpoint(), dataframe_endpoint(), fix_maturity(), fix_stock_sym(), freeze_panes_endpoint(), initialize(), positions_endpoint(), remove_comments() (+2 more)

### Community 16 - "app.py"
Cohesion: 0.13
Nodes (10): _api_guide(), _check_multipart(), _file_chunks(), _guide_url(), _index_heading(), _index_intro(), _index_page(), _register_core_routes() (+2 more)

### Community 18 - "Flapi design notes"
Cohesion: 0.09
Nodes (22): Acceptance tests, Acceptance tests for E4 and V1, Background work, Baseline at `5cfe473`, Collaborative editing, Deployment, Downloads, Dynamic trees (+14 more)

### Community 19 - "routing.py"
Cohesion: 0.12
Nodes (6): extract_variables_from_address(), get_url_dict(), register_api_endpoint(), register_endpoint_group(), register_endpoint_page(), register_url()

### Community 20 - ".__str__"
Cohesion: 0.11
Nodes (3): _jump_to_dropdown(), _stream_startup(), _theme_toggle_button()

### Community 21 - "response.py"
Cohesion: 0.15
Nodes (4): _attachment_headers(), _BytesResponse, DownloadResponse, RedirectResponse

### Community 24 - "Core Concepts"
Cohesion: 0.13
Nodes (13): HtmlComponent, PlotlyComponent, API Endpoints, Automatic Type Conversion, Components, Cookies, Core Concepts, Dependent choices in JavaScript forms (+5 more)

### Community 25 - "file_host.py"
Cohesion: 0.22
Nodes (9): _Asset, _document(), has_static_file(), _listing(), markdown_endpoint(), _NotFound, _resolve(), _root() (+1 more)

### Community 27 - "_run_and_verify_proxy"
Cohesion: 0.13
Nodes (8): FlaskEndpoint, _get_any_from_dict(), _run_and_verify_proxy(), wrap_flask_func(), inner_func(), wrap_robyn_func(), dispatch(), inner_func()

### Community 28 - "Details"
Cohesion: 0.12
Nodes (17): 10. Local Caddy setup, 11. Collaborative editing, 12. Deployment, 1.5 release notes, 1. Live feed reliability, 2. Table verification, 3. Single-user editing, 4. Live dashboards (+9 more)

### Community 30 - "request.py"
Cohesion: 0.14
Nodes (5): Anti-Patterns to Avoid, get_request_context(), RequestProvider, set_cookie(), set_request_context()

### Community 31 - "setup_project.py"
Cohesion: 0.25
Nodes (7): create_directory(), _create_empty(), create_file(), _create_starter(), _install_assets(), main(), setup_project()

### Community 32 - "proxy.py"
Cohesion: 0.16
Nodes (4): check_flask_proxy(), checked_headers(), FastAPIProxy, _verify()

### Community 34 - "collaborative.py"
Cohesion: 0.16
Nodes (4): Positions, register(), SharedGrid, Shared positions

### Community 35 - "Flapi examples"
Cohesion: 0.13
Nodes (15): Background reports, Call the APIs from Python, Compare Bob and George, Daily positions, Dynamic tree, Edit and save positions, Find a working example, Flapi examples (+7 more)

### Community 36 - "subprocess"
Cohesion: 0.22
Nodes (5): ensure_links(), _is_submodule(), _link(), main(), main()

### Community 37 - ".register_url"
Cohesion: 0.15
Nodes (5): Server-generated reports, get_example_sources(), prepare_route(), register_endpoint(), URLreg

### Community 40 - "_DownloadBody"
Cohesion: 0.19
Nodes (3): _DownloadBody, StreamDownloadResponse, stream_response()

### Community 41 - "examples/README.md"
Cohesion: 0.33
Nodes (3): Features and examples, Flapi backlog, Reliability and compatibility

### Community 42 - "verification.py"
Cohesion: 0.22
Nodes (5): Optional live table verification, _canonical(), frame_checksum(), frame_records(), _wire_value()

### Community 43 - "watchStream"
Cohesion: 0.29
Nodes (12): frameChecksum(), watchStream(), accept(), drain(), expired(), freeze(), interrupted(), processBatch() (+4 more)

### Community 45 - "example_sources.py"
Cohesion: 0.19
Nodes (4): get_flapi_tag(), read_manifest(), tagged_examples(), Run the full example server

### Community 46 - "AuthenticationError"
Cohesion: 0.19
Nodes (4): AuthenticationError, BadAccessError, handle(), _dispatch()

### Community 51 - "InitializationError"
Cohesion: 0.24
Nodes (4): initialize(), _prepare_config(), InitializationError, configure_proxy()

### Community 54 - "sharedEditor"
Cohesion: 0.36
Nodes (9): sharedEditor(), bind(), button(), receive(), record(), refresh(), render(), start() (+1 more)

### Community 55 - "setup_assets.py"
Cohesion: 0.27
Nodes (4): _download(), _extract_package(), main(), setup_assets()

### Community 56 - "Ionbus Flapi reference"
Cohesion: 0.18
Nodes (11): Config, Dash Integration, Directory Structure, extract_variables_from_address, Ionbus Flapi reference, Maintainer releases, Module workers, Server Shutdown (+3 more)

### Community 59 - "Deploy Flapi behind Caddy or Nginx"
Cohesion: 0.20
Nodes (10): Acceptance checks, Build and export with Podman, Deploy Flapi behind Caddy or Nginx, Local development, Native services and Proxmox LXC, One Compose file, two profiles, Optional Google accounts, Scheduled restarts with rootless Podman (+2 more)

### Community 61 - "pandas"
Cohesion: 0.31
Nodes (5): _sample_positions(), personal_grid(), personal_settings(), register(), who_am_i()

### Community 62 - "ionbus_flapi"
Cohesion: 0.24
Nodes (3): edit_positions(), save_positions(), What the server receives

### Community 63 - "Backend packages"
Cohesion: 0.20
Nodes (10): Backend packages, Dash integrations, Development environment, Install all three servers and Dash, Installing Ionbus Flapi, Recommended installation, Refresh the package graph before a release, Request behavior (+2 more)

### Community 64 - "_register"
Cohesion: 0.22
Nodes (5): get_flapi(), register_markdown_endpoint(), _register(), register_markdown(), Serving Markdown and browsing static files

### Community 65 - "RobynFlapiApp"
Cohesion: 0.25
Nodes (3): RobynFlapiApp, watch_shutdown(), register_static()

### Community 66 - "assets.py"
Cohesion: 0.33
Nodes (3): complete(), configure_assets(), latest_versions()

### Community 68 - "NoContextError"
Cohesion: 0.28
Nodes (3): FlapiError, NoContextError, NotInitializedError

### Community 69 - "Real-Time Data Streaming"
Cohesion: 0.28
Nodes (7): Dynamic trees, EventStreamTypes, Live feed reliability, Pause and resume, Real-Time Data Streaming, Several live tabs, Synchronized dashboard updates

### Community 71 - "ionbus_utils_logging_utils"
Cohesion: 0.28
Nodes (3): api_error_function(), api_mirror_function(), initialize()

### Community 72 - "Explore the Flapi example server"
Cohesion: 0.22
Nodes (6): Call the server from Python, Explore the Flapi example server, Publish a page of your own, Three things to try, Watch a daily job resume, Change the page theme

### Community 73 - "Grids/downloads.py"
Cohesion: 0.33
Nodes (5): _build_report(), downloads(), full_report(), orders(), Download orders

### Community 74 - "Grids/paged.py"
Cohesion: 0.42
Nodes (6): data(), export(), page(), paged_orders(), query(), records()

### Community 75 - "gridEditor"
Cohesion: 0.44
Nodes (7): gridEditor(), bind(), payload(), restore(), show(), submit(), syncButtons()

### Community 76 - "gridSettings"
Cohesion: 0.31
Nodes (6): gridSettings(), apply(), capture(), restoreFilters(), save(), unavailable()

### Community 79 - "Dashboard"
Cohesion: 0.29
Nodes (4): Dashboard, snapshot(), How one tick reaches three views, Live portfolio dashboard

### Community 80 - "Real-Time Data Streaming (SSE)"
Cohesion: 0.25
Nodes (4): Verified P&L, EventStreamTypes, Real-Time Data Streaming (SSE), FrameVerification

### Community 81 - "prepare_url"
Cohesion: 0.25
Nodes (3): FlaskRoutingProvider, prepare_asset_url(), prepare_url()

### Community 84 - "live_plots_endpoint"
Cohesion: 0.33
Nodes (6): live_plots_endpoint(), Change one setting, Live plots, Live tree grid, Trace four prices through Python, Try it

### Community 86 - "require_json_post"
Cohesion: 0.29
Nodes (5): Collaborative grid saves, _JsonRejection, require_json_post(), checked(), Local Caddy example

### Community 87 - "FastAPIEndpoint"
Cohesion: 0.29
Nodes (3): FastAPIEndpoint, wrap_fastapi_func(), inner_func()

### Community 90 - "Call a Flapi API from Python"
Cohesion: 0.33
Nodes (6): Ask for five rows, Call a Flapi API from Python, Cloudflare Access, Other gateways, Start with Requests, Which endpoint should I call?

### Community 91 - "gridDownloads"
Cohesion: 0.40
Nodes (3): gridDownloads(), refresh(), selection()

### Community 92 - "Ionbus Flapi"
Cohesion: 0.33
Nodes (6): Copy the example server, Installation, Ionbus Flapi, Learn more, Quick start, Start with an empty server

### Community 93 - "Setup Script"
Cohesion: 0.33
Nodes (6): Create a starter project, Create an empty server, Host the browser libraries locally, Link examples for development, Setup Script, Update a copied example server

### Community 95 - "Themes"
Cohesion: 0.40
Nodes (4): get_app_name(), Homepage description, Markdown, Themes

### Community 96 - "Flapi development on Windows ARM64"
Cohesion: 0.40
Nodes (4): ARM64 Linux under WSL 2, Flapi development on Windows ARM64, Native Windows ARM64, Windows 11 x64 fallback

### Community 98 - "Build a server by hand"
Cohesion: 0.40
Nodes (5): 1. Create a Config File, 2. Create an Endpoint Module, 3. Create the Main App, 4. Run, Build a server by hand

### Community 99 - "is_shutting_down"
Cohesion: 0.40
Nodes (3): Data initialization, is_shutting_down(), register_shutdown_callback()

## Knowledge Gaps
- **37 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.
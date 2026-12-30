# Graph Report - ionbus_flapi  (2026-12-30)

## Corpus Check
- 75 files · ~72,562 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1384 nodes · 2518 edges · 97 communities (63 shown, 34 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 260 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- json
- response.py
- config.py
- Forms/endpoints.py
- Flapi - AI Assistant Guide
- layout.py
- LiveData/endpoints.py
- shutdown.py
- FlapiPage
- FormComponent
- Grids/endpoints.py
- Layout/endpoints.py
- Dash/endpoints.py
- file_host.py
- EventStreamManager
- example_project.py
- Flapi design notes
- app.py
- spreadsheet.py
- re
- AuthenticationError
- .__str__
- setup_proxy.py
- routing.py
- dataframe.py
- FrameComponent
- base.py
- Flapi examples
- setup_project.py
- Endpoint
- subprocess
- BaseComponent
- MarkdownComponent
- HTTPRequest
- Details
- verification.py
- watchStream
- FlapiApp
- collaborative.py
- Grids/downloads.py
- FlaskFlapiApp
- EventStream
- InitializationError
- NoContextError
- Plots/endpoints.py
- request.py
- __init__.py
- sharedEditor
- setup_assets.py
- .custom_404_handler
- .__init__
- FlapiEnum
- Backend packages
- .verify_request
- RoutingProvider
- FastAPIFlapiApp
- assets.py
- PagedFrameComponent
- Real-Time Data Streaming
- EventStreamTypes
- ionbus_utils_logging_utils
- Grids/paged.py
- gridEditor
- gridSettings
- Core Concepts
- DashPool
- .register_url
- FlaskRoutingProvider
- text.py
- Dashboard
- Real-Time Data Streaming (SSE)
- wrap_robyn_func
- prepare_url
- RobynFlapiApp
- Deploy Flapi behind Caddy or Nginx
- pandas
- setup_deployment.py
- Explore the Flapi example server
- live_tree_endpoint
- gridDownloads
- Ionbus Flapi
- Flapi development on Windows ARM64
- VerifiedPnL
- _get_any_from_dict
- initialize_routing
- create_static_files
- Flapi backlog
- load
- gridWorkbook

## God Nodes (most connected - your core abstractions)
1. `FlapiPage` - 78 edges
2. `FrameComponent` - 26 edges
3. `EventStreamManager` - 25 edges
4. `BaseComponent` - 21 edges
5. `Flapi - AI Assistant Guide` - 20 edges
6. `HTTPRequest` - 19 edges
7. `initialize()` - 18 edges
8. `Flapi design notes` - 17 edges
9. `FormComponent` - 17 edges
10. `initialize()` - 16 edges

## Surprising Connections (you probably didn't know these)
- `Serving Markdown and browsing static files` --references--> `register_markdown_endpoint()`  [INFERRED]
  REFERENCE.md → components/text.py
- `Markdown` --references--> `MarkdownComponent`  [INFERRED]
  REFERENCE.md → components/text.py
- `FrameComponent` --references--> `FrameComponent`  [INFERRED]
  readme_ai.md → components/dataframe.py
- `How the views stay in sync` --references--> `FormComponent`  [INFERRED]
  examples/README.md → components/form.py
- `Components` --references--> `FrameComponent`  [INFERRED]
  REFERENCE.md → components/dataframe.py

## Import Cycles
- None detected.

## Communities (97 total, 34 thin omitted)

### Community 0 - "json"
Cohesion: 0.06
Nodes (24): _choices(), GridDownloads, owner(), register(), download(), lookup(), result(), status() (+16 more)

### Community 1 - "response.py"
Cohesion: 0.06
Nodes (13): Collaborative grid saves, _attachment_headers(), BaseEndpointResponse, _BytesResponse, _DownloadBody, EventStreamResponse, _JsonRejection, RedirectResponse (+5 more)

### Community 2 - "config.py"
Cohesion: 0.05
Nodes (31): get_app_name(), get_config(), get_group_config(), _initializing_config(), set_app_name(), set_config(), 1. Create a Config File, 2. Create an Endpoint Module (+23 more)

### Community 3 - "Forms/endpoints.py"
Cohesion: 0.09
Nodes (18): account_report(), _sample_positions(), actual_chat_js_form(), ai_chat_emulator(), chat_function(), compare_options(), _contracts(), fake_chat_form() (+10 more)

### Community 4 - "Flapi - AI Assistant Guide"
Cohesion: 0.06
Nodes (36): API Endpoints, Auto-Refresh, Bundled example code, ColumnsContainer, Common Patterns, Component Reference, Conditional Content, Configuration (+28 more)

### Community 5 - "layout.py"
Cohesion: 0.08
Nodes (8): banner_html(), ColumnsContainer, component_factory(), component_ready_js(), Container, IframeComponent, pop_banner_js(), Tutorials and forms

### Community 6 - "LiveData/endpoints.py"
Cohesion: 0.10
Nodes (15): _cleanup(), _data_generation_thread(), dynamic_tree(), initialize(), l2_book_endpoint(), _l2_data_generation_thread(), live_plots_endpoint(), live_prices_endpoint() (+7 more)

### Community 7 - "shutdown.py"
Cohesion: 0.08
Nodes (10): get_request_context(), set_cookie(), begin_shutdown(), _get_client_addr(), get_shutdown_event(), is_shutting_down(), register_shutdown_callback(), _run_shutdown_callbacks() (+2 more)

### Community 8 - "FlapiPage"
Cohesion: 0.11
Nodes (4): DashComponent, _css_style(), FlapiForwardPage, FlapiPage

### Community 9 - "FormComponent"
Cohesion: 0.12
Nodes (3): FormComponent, FormElement, is_form_update()

### Community 10 - "Grids/endpoints.py"
Cohesion: 0.10
Nodes (14): edit_positions(), save_positions(), color_grid_endpoint(), dataframe_endpoint(), fix_maturity(), fix_stock_sym(), freeze_panes_endpoint(), initialize() (+6 more)

### Community 11 - "Layout/endpoints.py"
Cohesion: 0.13
Nodes (11): _cleanup_layout_cache(), click_target_endpoint(), clickhooks_endpoint(), complicated_layout_endpoint(), _fake_history(), initialize(), markdown_endpoint(), simple_layout_endpoint() (+3 more)

### Community 12 - "Dash/endpoints.py"
Cohesion: 0.12
Nodes (9): create_date_range_slider(), dash_app1_set_callbacks(), update_output(), date_to_epoch_days(), epoch_days_to_date(), flask_dash(), initialize(), interesting_dates() (+1 more)

### Community 13 - "file_host.py"
Cohesion: 0.16
Nodes (12): _register_core_routes(), _Asset, _document(), _listing(), markdown_endpoint(), _NotFound, _register(), register_markdown() (+4 more)

### Community 15 - "example_project.py"
Cohesion: 0.17
Nodes (11): _action(), _apply(), _bundle(), _check_path(), _check_writable(), create_example(), _digest(), _publish() (+3 more)

### Community 16 - "Flapi design notes"
Cohesion: 0.09
Nodes (22): Acceptance tests, Acceptance tests for E4 and V1, Background work, Baseline at `5cfe473`, Collaborative editing, Deployment, Downloads, Dynamic trees (+14 more)

### Community 17 - "app.py"
Cohesion: 0.12
Nodes (7): _check_multipart(), _file_chunks(), _index_heading(), _index_intro(), _index_page(), _robyn_file(), has_static_file()

### Community 18 - "spreadsheet.py"
Cohesion: 0.15
Nodes (7): Server-side pagination, append_xlsx_row(), _csv_cell(), csv_chunks(), _missing(), write_only_workbook(), xlsx_chunks()

### Community 19 - "re"
Cohesion: 0.13
Nodes (5): ExampleSources, get_flapi_tag(), read_manifest(), tagged_examples(), Run the full example server

### Community 20 - "AuthenticationError"
Cohesion: 0.12
Nodes (6): check_flask_proxy(), checked_headers(), FastAPIProxy, _verify(), AuthenticationError, BadAccessError

### Community 21 - ".__str__"
Cohesion: 0.11
Nodes (3): _jump_to_dropdown(), _stream_startup(), _theme_toggle_button()

### Community 22 - "setup_proxy.py"
Cohesion: 0.24
Nodes (7): download(), executable(), _local_config(), main(), platform_key(), prepare(), set_user()

### Community 23 - "routing.py"
Cohesion: 0.13
Nodes (7): extract_variables_from_address(), get_example_sources(), get_url_dict(), register_api_endpoint(), register_endpoint_group(), register_endpoint_page(), register_url()

### Community 25 - "dataframe.py"
Cohesion: 0.13
Nodes (4): ClickHook, get_javascript_aggregation(), guess_width_for_column(), _validate_hooks()

### Community 26 - "FrameComponent"
Cohesion: 0.15
Nodes (6): FrameComponent, DataFrames with FrameComponent, Grid downloads, Saved grid settings, Saving grid edits, Two-axis scrolling and frozen panes

### Community 27 - "base.py"
Cohesion: 0.16
Nodes (5): HtmlComponent, ImageComponent, PlotlyComponent, Automatic Type Conversion, Components

### Community 28 - "Flapi examples"
Cohesion: 0.14
Nodes (15): Background reports, Change one setting, Compare Bob and George, Find a working example, Flapi examples, How the views stay in sync, Live plots, Live tree grid (+7 more)

### Community 29 - "setup_project.py"
Cohesion: 0.25
Nodes (7): create_directory(), _create_empty(), create_file(), _create_starter(), _install_assets(), main(), setup_project()

### Community 30 - "Endpoint"
Cohesion: 0.17
Nodes (3): Endpoint, error_page(), FastAPIEndpoint

### Community 31 - "subprocess"
Cohesion: 0.23
Nodes (5): ensure_links(), _is_submodule(), _link(), main(), main()

### Community 36 - "Details"
Cohesion: 0.13
Nodes (15): 10. Local Caddy setup, 11. Collaborative editing, 12. Deployment, 1. Live feed reliability, 2. Table verification, 3. Single-user editing, 4. Live dashboards, 5. Downloads (+7 more)

### Community 37 - "verification.py"
Cohesion: 0.22
Nodes (5): Optional live table verification, _canonical(), frame_checksum(), frame_records(), _wire_value()

### Community 38 - "watchStream"
Cohesion: 0.29
Nodes (12): frameChecksum(), watchStream(), accept(), drain(), expired(), freeze(), interrupted(), processBatch() (+4 more)

### Community 39 - "FlapiApp"
Cohesion: 0.15
Nodes (3): FlapiApp, get_flapi(), register_markdown_endpoint()

### Community 40 - "collaborative.py"
Cohesion: 0.19
Nodes (3): Positions, register(), SharedGrid

### Community 41 - "Grids/downloads.py"
Cohesion: 0.22
Nodes (6): _build_report(), downloads(), full_report(), orders(), Download orders, DownloadResponse

### Community 45 - "InitializationError"
Cohesion: 0.24
Nodes (4): initialize(), _prepare_config(), InitializationError, configure_proxy()

### Community 46 - "NoContextError"
Cohesion: 0.22
Nodes (4): serve(), FlapiError, NoContextError, NotInitializedError

### Community 51 - "sharedEditor"
Cohesion: 0.36
Nodes (9): sharedEditor(), bind(), button(), receive(), record(), refresh(), render(), start() (+1 more)

### Community 52 - "setup_assets.py"
Cohesion: 0.27
Nodes (4): _download(), _extract_package(), main(), setup_assets()

### Community 54 - ".__init__"
Cohesion: 0.29
Nodes (3): cleanup_frame_values_for_js(), _normalize_column_hooks(), _settings_names()

### Community 55 - "FlapiEnum"
Cohesion: 0.20
Nodes (4): FlapiEnum, FlaskEndpoint, wrap_flask_func(), inner_func()

### Community 56 - "Backend packages"
Cohesion: 0.20
Nodes (10): Backend packages, Dash integrations, Development environment, Install all three servers and Dash, Installing Ionbus Flapi, Recommended installation, Refresh the package graph before a release, Request behavior (+2 more)

### Community 57 - ".verify_request"
Cohesion: 0.22
Nodes (4): _get_any_from_dict(), _run_and_verify_proxy(), handle(), _dispatch()

### Community 60 - "assets.py"
Cohesion: 0.33
Nodes (3): complete(), configure_assets(), latest_versions()

### Community 62 - "Real-Time Data Streaming"
Cohesion: 0.28
Nodes (7): Dynamic trees, EventStreamTypes, Live feed reliability, Pause and resume, Real-Time Data Streaming, Several live tabs, Synchronized dashboard updates

### Community 64 - "ionbus_utils_logging_utils"
Cohesion: 0.28
Nodes (3): api_error_function(), api_mirror_function(), initialize()

### Community 65 - "Grids/paged.py"
Cohesion: 0.42
Nodes (6): data(), export(), page(), paged_orders(), query(), records()

### Community 66 - "gridEditor"
Cohesion: 0.44
Nodes (7): gridEditor(), bind(), payload(), restore(), show(), submit(), syncButtons()

### Community 67 - "gridSettings"
Cohesion: 0.31
Nodes (6): gridSettings(), apply(), capture(), restoreFilters(), save(), unavailable()

### Community 68 - "Core Concepts"
Cohesion: 0.22
Nodes (9): API Endpoints, Cookies, Core Concepts, Dependent choices in JavaScript forms, FlapiPage, Forms, Layouts with ColumnsContainer, Local proxy and identity (+1 more)

### Community 73 - "Dashboard"
Cohesion: 0.29
Nodes (4): Dashboard, snapshot(), How one tick reaches three views, Live portfolio dashboard

### Community 74 - "Real-Time Data Streaming (SSE)"
Cohesion: 0.25
Nodes (4): Verified P&L, EventStreamTypes, Real-Time Data Streaming (SSE), FrameVerification

### Community 75 - "wrap_robyn_func"
Cohesion: 0.29
Nodes (5): wrap_fastapi_func(), inner_func(), wrap_robyn_func(), dispatch(), inner_func()

### Community 76 - "prepare_url"
Cohesion: 0.25
Nodes (5): Anti-Patterns to Avoid, Server-generated reports, prepare_asset_url(), prepare_route(), prepare_url()

### Community 78 - "Deploy Flapi behind Caddy or Nginx"
Cohesion: 0.29
Nodes (7): Acceptance checks, Deploy Flapi behind Caddy or Nginx, Local development, Native services and Proxmox LXC, One Compose file, two profiles, Optional Google accounts, Tailscale Serve

### Community 79 - "pandas"
Cohesion: 0.52
Nodes (4): personal_grid(), personal_settings(), register(), who_am_i()

### Community 81 - "Explore the Flapi example server"
Cohesion: 0.33
Nodes (4): Explore the Flapi example server, Publish a page of your own, Three things to try, Change the page theme

### Community 82 - "live_tree_endpoint"
Cohesion: 0.40
Nodes (4): live_tree_endpoint(), _positions(), _tree_update(), Trace one price change

### Community 83 - "gridDownloads"
Cohesion: 0.40
Nodes (3): gridDownloads(), refresh(), selection()

### Community 84 - "Ionbus Flapi"
Cohesion: 0.33
Nodes (6): Copy the example server, Installation, Ionbus Flapi, Learn more, Quick start, Start with an empty server

### Community 85 - "Flapi development on Windows ARM64"
Cohesion: 0.40
Nodes (4): ARM64 Linux under WSL 2, Flapi development on Windows ARM64, Native Windows ARM64, Windows 11 x64 fallback

### Community 91 - "Flapi backlog"
Cohesion: 0.67
Nodes (3): Features and examples, Flapi backlog, Reliability and compatibility

## Knowledge Gaps
- **34 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.
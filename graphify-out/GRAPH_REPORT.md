# Graph Report - ionbus_flapi  (2026-12-30)

## Corpus Check
- 75 files · ~72,993 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1386 nodes · 2520 edges · 89 communities (60 shown, 29 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 260 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- response.py
- json
- dataframe.py
- LiveData/endpoints.py
- pandas
- Flapi examples
- spreadsheet.py
- Flapi - AI Assistant Guide
- layout.py
- Forms/endpoints.py
- FlapiPage
- FormComponent
- Ionbus Flapi reference
- Layout/endpoints.py
- AuthenticationError
- Dash/endpoints.py
- example_project.py
- InitializationError
- Flapi design notes
- app.py
- re
- Endpoint
- .__str__
- EventStream
- setup_proxy.py
- base.py
- request.py
- EventStreamManager
- shutdown.py
- _run_and_verify_proxy
- file_host.py
- setup_project.py
- BaseComponent
- ionbus_flapi
- HTTPRequest
- Details
- examples/README.md
- MarkdownComponent
- verification.py
- watchStream
- pathlib
- routing.py
- FlaskFlapiApp
- yaml
- Grids/downloads.py
- RoutingProvider
- Plots/endpoints.py
- sharedEditor
- .register_endpoint
- .custom_404_handler
- Backend packages
- setup_assets.py
- subprocess
- .register_url
- FastAPIFlapiApp
- FlapiApp
- assets.py
- Deploy Flapi behind Caddy or Nginx
- Real-Time Data Streaming
- EventStreamTypes
- ionbus_utils_logging_utils
- Grids/paged.py
- gridEditor
- gridSettings
- prepare_url
- Core Concepts
- DashPool
- _register
- RobynFlapiApp
- text.py
- Real-Time Data Streaming (SSE)
- begin_shutdown
- Explore the Flapi example server
- gridDownloads
- Ionbus Flapi
- Flapi development on Windows ARM64
- _get_any_from_dict
- initialize_routing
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

## Communities (89 total, 29 thin omitted)

### Community 0 - "response.py"
Cohesion: 0.06
Nodes (13): Collaborative grid saves, _attachment_headers(), BaseEndpointResponse, _BytesResponse, _DownloadBody, EventStreamResponse, _JsonRejection, RedirectResponse (+5 more)

### Community 1 - "json"
Cohesion: 0.07
Nodes (22): owner(), register(), download(), lookup(), result(), status(), submit(), report() (+14 more)

### Community 2 - "dataframe.py"
Cohesion: 0.06
Nodes (15): cleanup_frame_values_for_js(), ClickHook, FrameComponent, get_javascript_aggregation(), guess_width_for_column(), _normalize_column_hooks(), _settings_names(), _validate_hooks() (+7 more)

### Community 3 - "LiveData/endpoints.py"
Cohesion: 0.08
Nodes (20): _cleanup(), _data_generation_thread(), dynamic_tree(), initialize(), l2_book_endpoint(), _l2_data_generation_thread(), live_plots_endpoint(), live_prices_endpoint() (+12 more)

### Community 4 - "pandas"
Cohesion: 0.09
Nodes (18): register(), edit_positions(), save_positions(), color_grid_endpoint(), dataframe_endpoint(), fix_maturity(), fix_stock_sym(), freeze_panes_endpoint() (+10 more)

### Community 5 - "Flapi examples"
Cohesion: 0.06
Nodes (22): PagedFrameComponent, Positions, SharedGrid, Background reports, Change one setting, Compare Bob and George, Edit and save positions, Find a working example (+14 more)

### Community 6 - "spreadsheet.py"
Cohesion: 0.07
Nodes (13): FlapiEnum, get_config(), get_group_config(), _initializing_config(), set_app_name(), set_config(), Server-side pagination, append_xlsx_row() (+5 more)

### Community 7 - "Flapi - AI Assistant Guide"
Cohesion: 0.06
Nodes (36): API Endpoints, Auto-Refresh, Bundled example code, ColumnsContainer, Common Patterns, Component Reference, Conditional Content, Configuration (+28 more)

### Community 8 - "layout.py"
Cohesion: 0.08
Nodes (8): banner_html(), ColumnsContainer, component_factory(), component_ready_js(), Container, IframeComponent, pop_banner_js(), Tutorials and forms

### Community 9 - "Forms/endpoints.py"
Cohesion: 0.11
Nodes (17): account_report(), actual_chat_js_form(), ai_chat_emulator(), chat_function(), compare_options(), _contracts(), fake_chat_form(), form_only_submit() (+9 more)

### Community 10 - "FlapiPage"
Cohesion: 0.11
Nodes (4): DashComponent, _css_style(), FlapiForwardPage, FlapiPage

### Community 11 - "FormComponent"
Cohesion: 0.12
Nodes (3): FormComponent, FormElement, is_form_update()

### Community 12 - "Ionbus Flapi reference"
Cohesion: 0.07
Nodes (26): get_app_name(), 1. Create a Config File, 2. Create an Endpoint Module, 3. Create the Main App, 4. Run, Build a server by hand, Config, Create a starter project (+18 more)

### Community 13 - "Layout/endpoints.py"
Cohesion: 0.13
Nodes (11): _cleanup_layout_cache(), click_target_endpoint(), clickhooks_endpoint(), complicated_layout_endpoint(), _fake_history(), initialize(), markdown_endpoint(), simple_layout_endpoint() (+3 more)

### Community 14 - "AuthenticationError"
Cohesion: 0.11
Nodes (8): check_flask_proxy(), checked_headers(), FastAPIProxy, _verify(), AuthenticationError, BadAccessError, handle(), _dispatch()

### Community 15 - "Dash/endpoints.py"
Cohesion: 0.12
Nodes (9): create_date_range_slider(), dash_app1_set_callbacks(), update_output(), date_to_epoch_days(), epoch_days_to_date(), flask_dash(), initialize(), interesting_dates() (+1 more)

### Community 16 - "example_project.py"
Cohesion: 0.16
Nodes (11): _action(), _apply(), _bundle(), _check_path(), _check_writable(), create_example(), _digest(), _publish() (+3 more)

### Community 17 - "InitializationError"
Cohesion: 0.12
Nodes (8): _check_multipart(), initialize(), _prepare_config(), FlapiError, InitializationError, NoContextError, NotInitializedError, configure_proxy()

### Community 18 - "Flapi design notes"
Cohesion: 0.09
Nodes (22): Acceptance tests, Acceptance tests for E4 and V1, Background work, Baseline at `5cfe473`, Collaborative editing, Deployment, Downloads, Dynamic trees (+14 more)

### Community 19 - "app.py"
Cohesion: 0.12
Nodes (8): _file_chunks(), _index_heading(), _index_intro(), _index_page(), _register_core_routes(), _robyn_file(), serve(), has_static_file()

### Community 20 - "re"
Cohesion: 0.13
Nodes (5): ExampleSources, get_flapi_tag(), read_manifest(), tagged_examples(), Run the full example server

### Community 21 - "Endpoint"
Cohesion: 0.13
Nodes (4): Endpoint, error_page(), FastAPIEndpoint, FlaskEndpoint

### Community 22 - ".__str__"
Cohesion: 0.11
Nodes (3): _jump_to_dropdown(), _stream_startup(), _theme_toggle_button()

### Community 24 - "setup_proxy.py"
Cohesion: 0.24
Nodes (7): download(), executable(), _local_config(), main(), platform_key(), prepare(), set_user()

### Community 25 - "base.py"
Cohesion: 0.15
Nodes (6): HtmlComponent, ImageComponent, PlotlyComponent, Render Markdown from Python, Automatic Type Conversion, Components

### Community 26 - "request.py"
Cohesion: 0.13
Nodes (4): get_request_context(), RequestProvider, set_cookie(), set_request_context()

### Community 28 - "shutdown.py"
Cohesion: 0.14
Nodes (6): _get_client_addr(), get_shutdown_event(), is_shutting_down(), register_shutdown_callback(), shutdown_endpoint(), _shutdown_response()

### Community 29 - "_run_and_verify_proxy"
Cohesion: 0.15
Nodes (9): _get_any_from_dict(), _run_and_verify_proxy(), wrap_fastapi_func(), inner_func(), wrap_flask_func(), inner_func(), wrap_robyn_func(), dispatch() (+1 more)

### Community 30 - "file_host.py"
Cohesion: 0.25
Nodes (8): _Asset, _document(), _listing(), markdown_endpoint(), _NotFound, _resolve(), _root(), _serve()

### Community 31 - "setup_project.py"
Cohesion: 0.25
Nodes (7): create_directory(), _create_empty(), create_file(), _create_starter(), _install_assets(), main(), setup_project()

### Community 33 - "ionbus_flapi"
Cohesion: 0.16
Nodes (3): _sample_positions(), Dashboard, snapshot()

### Community 35 - "Details"
Cohesion: 0.13
Nodes (15): 10. Local Caddy setup, 11. Collaborative editing, 12. Deployment, 1. Live feed reliability, 2. Table verification, 3. Single-user editing, 4. Live dashboards, 5. Downloads (+7 more)

### Community 36 - "examples/README.md"
Cohesion: 0.33
Nodes (3): Features and examples, Flapi backlog, Reliability and compatibility

### Community 38 - "verification.py"
Cohesion: 0.22
Nodes (5): Optional live table verification, _canonical(), frame_checksum(), frame_records(), _wire_value()

### Community 39 - "watchStream"
Cohesion: 0.29
Nodes (12): frameChecksum(), watchStream(), accept(), drain(), expired(), freeze(), interrupted(), processBatch() (+4 more)

### Community 42 - "routing.py"
Cohesion: 0.17
Nodes (4): extract_variables_from_address(), get_example_sources(), get_url_dict(), register_endpoint_group()

### Community 44 - "yaml"
Cohesion: 0.24
Nodes (3): main(), main(), prepare()

### Community 45 - "Grids/downloads.py"
Cohesion: 0.24
Nodes (6): _build_report(), downloads(), full_report(), orders(), Download orders, DownloadResponse

### Community 46 - "RoutingProvider"
Cohesion: 0.20
Nodes (3): FastAPIRoutingProvider, register_dash_endpoint(), RoutingProvider

### Community 48 - "sharedEditor"
Cohesion: 0.36
Nodes (9): sharedEditor(), bind(), button(), receive(), record(), refresh(), render(), start() (+1 more)

### Community 49 - ".register_endpoint"
Cohesion: 0.20
Nodes (3): register_api_endpoint(), register_endpoint(), register_endpoint_page()

### Community 52 - "Backend packages"
Cohesion: 0.20
Nodes (10): Backend packages, Dash integrations, Development environment, Install all three servers and Dash, Installing Ionbus Flapi, Recommended installation, Refresh the package graph before a release, Request behavior (+2 more)

### Community 53 - "setup_assets.py"
Cohesion: 0.31
Nodes (4): _download(), _extract_package(), main(), setup_assets()

### Community 54 - "subprocess"
Cohesion: 0.36
Nodes (4): ensure_links(), _is_submodule(), _link(), main()

### Community 55 - ".register_url"
Cohesion: 0.20
Nodes (4): Server-generated reports, prepare_route(), register_url(), URLreg

### Community 58 - "assets.py"
Cohesion: 0.33
Nodes (3): complete(), configure_assets(), latest_versions()

### Community 59 - "Deploy Flapi behind Caddy or Nginx"
Cohesion: 0.22
Nodes (9): Acceptance checks, Build and export with Podman, Deploy Flapi behind Caddy or Nginx, Local development, Native services and Proxmox LXC, One Compose file, two profiles, Optional Google accounts, Standalone OCI image (+1 more)

### Community 60 - "Real-Time Data Streaming"
Cohesion: 0.28
Nodes (7): Dynamic trees, EventStreamTypes, Live feed reliability, Pause and resume, Real-Time Data Streaming, Several live tabs, Synchronized dashboard updates

### Community 62 - "ionbus_utils_logging_utils"
Cohesion: 0.28
Nodes (3): api_error_function(), api_mirror_function(), initialize()

### Community 63 - "Grids/paged.py"
Cohesion: 0.42
Nodes (6): data(), export(), page(), paged_orders(), query(), records()

### Community 64 - "gridEditor"
Cohesion: 0.44
Nodes (7): gridEditor(), bind(), payload(), restore(), show(), submit(), syncButtons()

### Community 65 - "gridSettings"
Cohesion: 0.31
Nodes (6): gridSettings(), apply(), capture(), restoreFilters(), save(), unavailable()

### Community 67 - "prepare_url"
Cohesion: 0.22
Nodes (4): Anti-Patterns to Avoid, FlaskRoutingProvider, prepare_asset_url(), prepare_url()

### Community 68 - "Core Concepts"
Cohesion: 0.22
Nodes (9): API Endpoints, Cookies, Core Concepts, Dependent choices in JavaScript forms, FlapiPage, Forms, Layouts with ColumnsContainer, Local proxy and identity (+1 more)

### Community 70 - "_register"
Cohesion: 0.25
Nodes (4): get_flapi(), register_markdown_endpoint(), _register(), register_markdown()

### Community 73 - "Real-Time Data Streaming (SSE)"
Cohesion: 0.25
Nodes (4): Verified P&L, EventStreamTypes, Real-Time Data Streaming (SSE), FrameVerification

### Community 76 - "Explore the Flapi example server"
Cohesion: 0.33
Nodes (4): Explore the Flapi example server, Publish a page of your own, Three things to try, Change the page theme

### Community 77 - "gridDownloads"
Cohesion: 0.40
Nodes (3): gridDownloads(), refresh(), selection()

### Community 78 - "Ionbus Flapi"
Cohesion: 0.33
Nodes (6): Copy the example server, Installation, Ionbus Flapi, Learn more, Quick start, Start with an empty server

### Community 79 - "Flapi development on Windows ARM64"
Cohesion: 0.40
Nodes (4): ARM64 Linux under WSL 2, Flapi development on Windows ARM64, Native Windows ARM64, Windows 11 x64 fallback

## Knowledge Gaps
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.
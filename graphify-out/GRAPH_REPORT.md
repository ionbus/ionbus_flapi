# Graph Report - ionbus_flapi  (2026-12-31)

## Corpus Check
- 77 files · ~74,813 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1431 nodes · 2590 edges · 89 communities (66 shown, 23 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 255 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- reports.py
- Ionbus Flapi reference
- FrameComponent
- Flapi - AI Assistant Guide
- Layout/endpoints.py
- LiveData/endpoints.py
- Forms/endpoints.py
- Flapi examples
- spreadsheet.py
- response.py
- shutdown.py
- FormComponent
- Grids/endpoints.py
- FlapiApp
- BaseComponent
- Dash/endpoints.py
- example_project.py
- AuthenticationError
- ModuleWorkers
- base.py
- FlapiPage
- EventStreamManager
- HTTPRequest
- Flapi design notes
- app.py
- Endpoint
- MarkdownComponent
- .__str__
- EventStream
- file_host.py
- setup_proxy.py
- _DownloadBody
- _run_and_verify_proxy
- setup_project.py
- Details
- InitializationError
- subprocess
- layout.py
- re
- RoutingProvider
- routing.py
- examples/README.md
- pathlib
- verification.py
- watchStream
- ExampleSources
- pandas
- collaborative.py
- Grids/downloads.py
- _css_style
- request.py
- dashboard.py
- sharedEditor
- setup_assets.py
- .custom_404_handler
- Backend packages
- RobynFlapiApp
- assets.py
- Deploy Flapi behind Caddy or Nginx
- NoContextError
- Real-Time Data Streaming
- EventStreamTypes
- ionbus_utils_logging_utils
- Call a Flapi API from Python
- Grids/paged.py
- gridEditor
- gridSettings
- DashPool
- FastAPIRoutingProvider
- _register
- text.py
- Real-Time Data Streaming (SSE)
- .serve
- require_json_post
- prepare_url
- gridDownloads
- Ionbus Flapi
- Flapi development on Windows ARM64
- FlapiForwardPage
- initialize_routing
- load
- gridWorkbook

## God Nodes (most connected - your core abstractions)
1. `FlapiPage` - 78 edges
2. `FrameComponent` - 26 edges
3. `EventStreamManager` - 26 edges
4. `BaseComponent` - 21 edges
5. `Flapi - AI Assistant Guide` - 20 edges
6. `HTTPRequest` - 19 edges
7. `initialize()` - 18 edges
8. `Flapi design notes` - 17 edges
9. `FormComponent` - 17 edges
10. `Flapi examples` - 17 edges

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

## Communities (89 total, 23 thin omitted)

### Community 0 - "reports.py"
Cohesion: 0.08
Nodes (22): owner(), register(), download(), lookup(), result(), status(), submit(), report() (+14 more)

### Community 1 - "Ionbus Flapi reference"
Cohesion: 0.04
Nodes (34): FlapiEnum, get_app_name(), get_config(), get_group_config(), _initializing_config(), set_app_name(), set_config(), 1. Create a Config File (+26 more)

### Community 2 - "FrameComponent"
Cohesion: 0.06
Nodes (15): cleanup_frame_values_for_js(), ClickHook, FrameComponent, get_javascript_aggregation(), guess_width_for_column(), _normalize_column_hooks(), _settings_names(), _validate_hooks() (+7 more)

### Community 3 - "Flapi - AI Assistant Guide"
Cohesion: 0.05
Nodes (39): Anti-Patterns to Avoid, API Endpoints, Auto-Refresh, Bundled example code, ColumnsContainer, Common Patterns, Component Reference, Conditional Content (+31 more)

### Community 4 - "Layout/endpoints.py"
Cohesion: 0.08
Nodes (13): _cleanup_layout_cache(), click_target_endpoint(), clickhooks_endpoint(), complicated_layout_endpoint(), _fake_history(), initialize(), markdown_endpoint(), simple_layout_endpoint() (+5 more)

### Community 5 - "LiveData/endpoints.py"
Cohesion: 0.08
Nodes (18): dynamic_tree(), initialize(), l2_book_endpoint(), live_plots_endpoint(), live_prices_endpoint(), live_tree_endpoint(), _on_subscribe(), _on_unsubscribe() (+10 more)

### Community 6 - "Forms/endpoints.py"
Cohesion: 0.11
Nodes (17): account_report(), actual_chat_js_form(), ai_chat_emulator(), chat_function(), compare_options(), _contracts(), fake_chat_form(), form_only_submit() (+9 more)

### Community 7 - "Flapi examples"
Cohesion: 0.07
Nodes (22): PagedFrameComponent, Background reports, Call the APIs from Python, Change one setting, Compare Bob and George, Edit and save positions, Find a working example, Flapi examples (+14 more)

### Community 8 - "spreadsheet.py"
Cohesion: 0.09
Nodes (16): API Endpoints, Cookies, Core Concepts, Dependent choices in JavaScript forms, FlapiPage, Forms, Layouts with ColumnsContainer, Local proxy and identity (+8 more)

### Community 9 - "response.py"
Cohesion: 0.11
Nodes (4): BaseEndpointResponse, _BytesResponse, EventStreamResponse, RedirectResponse

### Community 10 - "shutdown.py"
Cohesion: 0.09
Nodes (11): begin_shutdown(), _get_client_addr(), get_shutdown_event(), is_shutting_down(), register_shutdown_callback(), request_shutdown(), _run_shutdown_callbacks(), shutdown_endpoint() (+3 more)

### Community 11 - "FormComponent"
Cohesion: 0.12
Nodes (3): FormComponent, FormElement, is_form_update()

### Community 12 - "Grids/endpoints.py"
Cohesion: 0.11
Nodes (12): edit_positions(), save_positions(), color_grid_endpoint(), dataframe_endpoint(), fix_maturity(), fix_stock_sym(), freeze_panes_endpoint(), initialize() (+4 more)

### Community 13 - "FlapiApp"
Cohesion: 0.09
Nodes (3): FastAPIFlapiApp, FlapiApp, FlaskFlapiApp

### Community 15 - "Dash/endpoints.py"
Cohesion: 0.12
Nodes (9): create_date_range_slider(), dash_app1_set_callbacks(), update_output(), date_to_epoch_days(), epoch_days_to_date(), flask_dash(), initialize(), interesting_dates() (+1 more)

### Community 16 - "example_project.py"
Cohesion: 0.17
Nodes (11): _action(), _apply(), _bundle(), _check_path(), _check_writable(), create_example(), _digest(), _publish() (+3 more)

### Community 17 - "AuthenticationError"
Cohesion: 0.11
Nodes (8): check_flask_proxy(), checked_headers(), FastAPIProxy, _verify(), AuthenticationError, BadAccessError, handle(), _dispatch()

### Community 18 - "ModuleWorkers"
Cohesion: 0.14
Nodes (3): _current_workers(), module_workers(), ModuleWorkers

### Community 19 - "base.py"
Cohesion: 0.11
Nodes (7): HtmlComponent, ImageComponent, PlotlyComponent, ColumnsContainer, Automatic Type Conversion, Components, Tutorials and forms

### Community 20 - "FlapiPage"
Cohesion: 0.13
Nodes (5): component_factory(), component_ready_js(), Container, IframeComponent, FlapiPage

### Community 22 - "HTTPRequest"
Cohesion: 0.13
Nodes (4): _get_any_from_dict(), HTTPRequest, set_request_context(), Identity and access

### Community 23 - "Flapi design notes"
Cohesion: 0.09
Nodes (22): Acceptance tests, Acceptance tests for E4 and V1, Background work, Baseline at `5cfe473`, Collaborative editing, Deployment, Downloads, Dynamic trees (+14 more)

### Community 24 - "app.py"
Cohesion: 0.12
Nodes (8): _check_multipart(), _file_chunks(), _index_heading(), _index_intro(), _index_page(), _register_core_routes(), _robyn_file(), serve()

### Community 25 - "Endpoint"
Cohesion: 0.13
Nodes (4): Endpoint, error_page(), FastAPIEndpoint, FlaskEndpoint

### Community 26 - "MarkdownComponent"
Cohesion: 0.11
Nodes (6): MarkdownComponent, Call the server from Python, Explore the Flapi example server, Publish a page of your own, Render Markdown from Python, Three things to try

### Community 27 - ".__str__"
Cohesion: 0.11
Nodes (3): _jump_to_dropdown(), _stream_startup(), _theme_toggle_button()

### Community 29 - "file_host.py"
Cohesion: 0.22
Nodes (9): _Asset, _document(), has_static_file(), _listing(), markdown_endpoint(), _NotFound, _resolve(), _root() (+1 more)

### Community 30 - "setup_proxy.py"
Cohesion: 0.24
Nodes (7): download(), executable(), _local_config(), main(), platform_key(), prepare(), set_user()

### Community 31 - "_DownloadBody"
Cohesion: 0.15
Nodes (4): _attachment_headers(), _DownloadBody, StreamDownloadResponse, stream_response()

### Community 32 - "_run_and_verify_proxy"
Cohesion: 0.15
Nodes (9): _get_any_from_dict(), _run_and_verify_proxy(), wrap_fastapi_func(), inner_func(), wrap_flask_func(), inner_func(), wrap_robyn_func(), dispatch() (+1 more)

### Community 33 - "setup_project.py"
Cohesion: 0.25
Nodes (7): create_directory(), _create_empty(), create_file(), _create_starter(), _install_assets(), main(), setup_project()

### Community 34 - "Details"
Cohesion: 0.12
Nodes (16): 10. Local Caddy setup, 11. Collaborative editing, 12. Deployment, 1. Live feed reliability, 2. Table verification, 3. Single-user editing, 4. Live dashboards, 5. Downloads (+8 more)

### Community 35 - "InitializationError"
Cohesion: 0.17
Nodes (5): initialize(), _prepare_config(), InitializationError, configure_proxy(), FlaskRoutingProvider

### Community 36 - "subprocess"
Cohesion: 0.23
Nodes (5): ensure_links(), _is_submodule(), _link(), main(), main()

### Community 39 - "re"
Cohesion: 0.17
Nodes (4): get_flapi_tag(), read_manifest(), tagged_examples(), Run the full example server

### Community 40 - "RoutingProvider"
Cohesion: 0.16
Nodes (3): register_endpoint(), RoutingProvider, URLreg

### Community 41 - "routing.py"
Cohesion: 0.16
Nodes (5): extract_variables_from_address(), get_url_dict(), register_api_endpoint(), register_endpoint_page(), register_url()

### Community 42 - "examples/README.md"
Cohesion: 0.33
Nodes (3): Features and examples, Flapi backlog, Reliability and compatibility

### Community 43 - "pathlib"
Cohesion: 0.15
Nodes (3): main(), prepare(), create_static_files()

### Community 44 - "verification.py"
Cohesion: 0.22
Nodes (5): Optional live table verification, _canonical(), frame_checksum(), frame_records(), _wire_value()

### Community 45 - "watchStream"
Cohesion: 0.29
Nodes (12): frameChecksum(), watchStream(), accept(), drain(), expired(), freeze(), interrupted(), processBatch() (+4 more)

### Community 46 - "ExampleSources"
Cohesion: 0.15
Nodes (3): ExampleSources, register_examples(), get_example_sources()

### Community 47 - "pandas"
Cohesion: 0.24
Nodes (5): _sample_positions(), personal_grid(), personal_settings(), register(), who_am_i()

### Community 48 - "collaborative.py"
Cohesion: 0.19
Nodes (3): Positions, register(), SharedGrid

### Community 50 - "Grids/downloads.py"
Cohesion: 0.24
Nodes (6): _build_report(), downloads(), full_report(), orders(), Download orders, DownloadResponse

### Community 53 - "dashboard.py"
Cohesion: 0.22
Nodes (4): Dashboard, snapshot(), How one tick reaches three views, Live portfolio dashboard

### Community 54 - "sharedEditor"
Cohesion: 0.36
Nodes (9): sharedEditor(), bind(), button(), receive(), record(), refresh(), render(), start() (+1 more)

### Community 55 - "setup_assets.py"
Cohesion: 0.27
Nodes (4): _download(), _extract_package(), main(), setup_assets()

### Community 58 - "Backend packages"
Cohesion: 0.20
Nodes (10): Backend packages, Dash integrations, Development environment, Install all three servers and Dash, Installing Ionbus Flapi, Recommended installation, Refresh the package graph before a release, Request behavior (+2 more)

### Community 59 - "RobynFlapiApp"
Cohesion: 0.25
Nodes (3): RobynFlapiApp, watch_shutdown(), register_static()

### Community 60 - "assets.py"
Cohesion: 0.33
Nodes (3): complete(), configure_assets(), latest_versions()

### Community 61 - "Deploy Flapi behind Caddy or Nginx"
Cohesion: 0.22
Nodes (9): Acceptance checks, Build and export with Podman, Deploy Flapi behind Caddy or Nginx, Local development, Native services and Proxmox LXC, One Compose file, two profiles, Optional Google accounts, Standalone OCI image (+1 more)

### Community 62 - "NoContextError"
Cohesion: 0.28
Nodes (3): FlapiError, NoContextError, NotInitializedError

### Community 63 - "Real-Time Data Streaming"
Cohesion: 0.28
Nodes (7): Dynamic trees, EventStreamTypes, Live feed reliability, Pause and resume, Real-Time Data Streaming, Several live tabs, Synchronized dashboard updates

### Community 65 - "ionbus_utils_logging_utils"
Cohesion: 0.28
Nodes (3): api_error_function(), api_mirror_function(), initialize()

### Community 66 - "Call a Flapi API from Python"
Cohesion: 0.22
Nodes (6): Ask for five rows, Call a Flapi API from Python, Cloudflare Access, Other gateways, Start with Requests, Change the page theme

### Community 67 - "Grids/paged.py"
Cohesion: 0.42
Nodes (6): data(), export(), page(), paged_orders(), query(), records()

### Community 68 - "gridEditor"
Cohesion: 0.44
Nodes (7): gridEditor(), bind(), payload(), restore(), show(), submit(), syncButtons()

### Community 69 - "gridSettings"
Cohesion: 0.31
Nodes (6): gridSettings(), apply(), capture(), restoreFilters(), save(), unavailable()

### Community 72 - "_register"
Cohesion: 0.25
Nodes (4): get_flapi(), register_markdown_endpoint(), _register(), register_markdown()

### Community 74 - "Real-Time Data Streaming (SSE)"
Cohesion: 0.25
Nodes (4): Verified P&L, EventStreamTypes, Real-Time Data Streaming (SSE), FrameVerification

### Community 77 - "require_json_post"
Cohesion: 0.29
Nodes (5): Collaborative grid saves, _JsonRejection, require_json_post(), checked(), Local Caddy example

### Community 78 - "prepare_url"
Cohesion: 0.29
Nodes (4): Server-generated reports, prepare_asset_url(), prepare_route(), prepare_url()

### Community 79 - "gridDownloads"
Cohesion: 0.40
Nodes (3): gridDownloads(), refresh(), selection()

### Community 80 - "Ionbus Flapi"
Cohesion: 0.33
Nodes (6): Copy the example server, Installation, Ionbus Flapi, Learn more, Quick start, Start with an empty server

### Community 81 - "Flapi development on Windows ARM64"
Cohesion: 0.40
Nodes (4): ARM64 Linux under WSL 2, Flapi development on Windows ARM64, Native Windows ARM64, Windows 11 x64 fallback

## Knowledge Gaps
- **23 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.
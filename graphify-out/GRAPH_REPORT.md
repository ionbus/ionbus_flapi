# Graph Report - ionbus_flapi  (2026-12-31)

## Corpus Check
- 80 files · ~76,790 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1473 nodes · 2674 edges · 91 communities (58 shown, 33 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 261 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- reports.py
- Flapi examples
- LiveData/endpoints.py
- Flapi - AI Assistant Guide
- Forms/endpoints.py
- Grids/endpoints.py
- spreadsheet.py
- response.py
- Ionbus Flapi reference
- workers.py
- shutdown.py
- FormComponent
- daily.py
- layout.py
- Layout/endpoints.py
- examples/README.md
- Dash/endpoints.py
- app.py
- example_project.py
- AuthenticationError
- dataframe.py
- EventStreamManager
- _DownloadBody
- HTTPRequest
- Flapi design notes
- Core Concepts
- request.py
- _run_and_verify_proxy
- BaseComponent
- FrameComponent
- example_sources.py
- .__str__
- Endpoint
- EventStream
- setup_proxy.py
- routing.py
- FastAPIFlapiApp
- FlapiPage
- file_host.py
- setup_project.py
- Details
- MarkdownComponent
- base.py
- Explore the Flapi example server
- verification.py
- watchStream
- yaml
- _css_style
- FlapiApp
- _register_core_routes
- InitializationError
- Plots/endpoints.py
- sharedEditor
- setup_assets.py
- .register_url
- .custom_404_handler
- re
- Backend packages
- subprocess
- RoutingProvider
- pandas
- Deploy Flapi behind Caddy or Nginx
- Real-Time Data Streaming
- EventStreamTypes
- ionbus_utils_logging_utils
- Grids/paged.py
- gridEditor
- gridSettings
- DashPool
- FastAPIRoutingProvider
- RobynFlapiApp
- Real-Time Data Streaming (SSE)
- .serve
- FlapiError
- .dependency
- pathlib
- components/downloads.py
- gridDownloads
- Ionbus Flapi
- create_static_files
- Flapi development on Windows ARM64
- guess_width_for_column
- initialize_routing
- load
- gridWorkbook

## God Nodes (most connected - your core abstractions)
1. `FlapiPage` - 79 edges
2. `FrameComponent` - 26 edges
3. `EventStreamManager` - 26 edges
4. `BaseComponent` - 21 edges
5. `Flapi - AI Assistant Guide` - 20 edges
6. `HTTPRequest` - 19 edges
7. `initialize()` - 18 edges
8. `Flapi examples` - 18 edges
9. `Flapi design notes` - 17 edges
10. `FormComponent` - 17 edges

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

## Communities (91 total, 33 thin omitted)

### Community 0 - "reports.py"
Cohesion: 0.07
Nodes (22): owner(), register(), download(), lookup(), result(), status(), submit(), report() (+14 more)

### Community 1 - "Flapi examples"
Cohesion: 0.05
Nodes (26): PagedFrameComponent, Positions, SharedGrid, snapshot(), Background reports, Call the APIs from Python, Change one setting, Compare Bob and George (+18 more)

### Community 2 - "LiveData/endpoints.py"
Cohesion: 0.07
Nodes (21): Dashboard, dynamic_tree(), initialize(), l2_book_endpoint(), live_plots_endpoint(), live_prices_endpoint(), live_tree_endpoint(), _on_subscribe() (+13 more)

### Community 3 - "Flapi - AI Assistant Guide"
Cohesion: 0.05
Nodes (38): Anti-Patterns to Avoid, API Endpoints, Auto-Refresh, Bundled example code, ColumnsContainer, Common Patterns, Component Reference, Conditional Content (+30 more)

### Community 4 - "Forms/endpoints.py"
Cohesion: 0.09
Nodes (18): account_report(), _sample_positions(), actual_chat_js_form(), ai_chat_emulator(), chat_function(), compare_options(), _contracts(), fake_chat_form() (+10 more)

### Community 5 - "Grids/endpoints.py"
Cohesion: 0.09
Nodes (18): _build_report(), downloads(), full_report(), orders(), edit_positions(), save_positions(), color_grid_endpoint(), dataframe_endpoint() (+10 more)

### Community 6 - "spreadsheet.py"
Cohesion: 0.08
Nodes (12): get_config(), get_group_config(), _initializing_config(), set_app_name(), set_config(), Server-side pagination, append_xlsx_row(), _csv_cell() (+4 more)

### Community 7 - "response.py"
Cohesion: 0.09
Nodes (6): _attachment_headers(), BaseEndpointResponse, _BytesResponse, DownloadResponse, EventStreamResponse, RedirectResponse

### Community 8 - "Ionbus Flapi reference"
Cohesion: 0.06
Nodes (30): get_app_name(), Overview, 1. Create a Config File, 2. Create an Endpoint Module, 3. Create the Main App, 4. Run, Build a server by hand, Config (+22 more)

### Community 9 - "workers.py"
Cohesion: 0.11
Nodes (7): _current_workers(), _module_context(), module_workers(), ModuleWorkers, _start_data(), refresh(), schedule()

### Community 10 - "shutdown.py"
Cohesion: 0.09
Nodes (11): begin_shutdown(), _get_client_addr(), get_shutdown_event(), is_shutting_down(), register_shutdown_callback(), request_shutdown(), _run_shutdown_callbacks(), shutdown_endpoint() (+3 more)

### Community 11 - "FormComponent"
Cohesion: 0.12
Nodes (3): FormComponent, FormElement, is_form_update()

### Community 12 - "daily.py"
Cohesion: 0.12
Nodes (9): build(), DailyData, restore(), schedule(), Snapshot, initialize(), initialize_data(), positions() (+1 more)

### Community 13 - "layout.py"
Cohesion: 0.10
Nodes (7): banner_html(), ColumnsContainer, component_factory(), component_ready_js(), Container, pop_banner_js(), Tutorials and forms

### Community 14 - "Layout/endpoints.py"
Cohesion: 0.13
Nodes (11): _cleanup_layout_cache(), click_target_endpoint(), clickhooks_endpoint(), complicated_layout_endpoint(), _fake_history(), initialize(), markdown_endpoint(), simple_layout_endpoint() (+3 more)

### Community 15 - "examples/README.md"
Cohesion: 0.17
Nodes (4): Features and examples, Flapi backlog, Reliability and compatibility, register()

### Community 16 - "Dash/endpoints.py"
Cohesion: 0.12
Nodes (9): create_date_range_slider(), dash_app1_set_callbacks(), update_output(), date_to_epoch_days(), epoch_days_to_date(), flask_dash(), initialize(), interesting_dates() (+1 more)

### Community 17 - "app.py"
Cohesion: 0.11
Nodes (9): _check_multipart(), _file_chunks(), _index_heading(), _index_intro(), _index_page(), initialize(), _prepare_config(), _robyn_file() (+1 more)

### Community 18 - "example_project.py"
Cohesion: 0.17
Nodes (11): _action(), _apply(), _bundle(), _check_path(), _check_writable(), create_example(), _digest(), _publish() (+3 more)

### Community 19 - "AuthenticationError"
Cohesion: 0.11
Nodes (8): check_flask_proxy(), checked_headers(), FastAPIProxy, _verify(), AuthenticationError, BadAccessError, handle(), _dispatch()

### Community 20 - "dataframe.py"
Cohesion: 0.13
Nodes (6): cleanup_frame_values_for_js(), ClickHook, get_javascript_aggregation(), _normalize_column_hooks(), _settings_names(), _validate_hooks()

### Community 22 - "_DownloadBody"
Cohesion: 0.12
Nodes (8): Collaborative grid saves, _DownloadBody, _JsonRejection, require_json_post(), checked(), StreamDownloadResponse, stream_response(), Local Caddy example

### Community 23 - "HTTPRequest"
Cohesion: 0.13
Nodes (4): _get_any_from_dict(), HTTPRequest, set_request_context(), Identity and access

### Community 24 - "Flapi design notes"
Cohesion: 0.09
Nodes (22): Acceptance tests, Acceptance tests for E4 and V1, Background work, Baseline at `5cfe473`, Collaborative editing, Deployment, Downloads, Dynamic trees (+14 more)

### Community 25 - "Core Concepts"
Cohesion: 0.11
Nodes (14): HtmlComponent, ImageComponent, PlotlyComponent, API Endpoints, Automatic Type Conversion, Components, Cookies, Core Concepts (+6 more)

### Community 27 - "_run_and_verify_proxy"
Cohesion: 0.12
Nodes (9): FlapiEnum, FastAPIEndpoint, _get_any_from_dict(), _run_and_verify_proxy(), wrap_fastapi_func(), inner_func(), wrap_robyn_func(), dispatch() (+1 more)

### Community 29 - "FrameComponent"
Cohesion: 0.13
Nodes (7): FrameComponent, NoContextError, DataFrames with FrameComponent, Grid downloads, Saved grid settings, Saving grid edits, Two-axis scrolling and frozen panes

### Community 30 - "example_sources.py"
Cohesion: 0.13
Nodes (5): ExampleSources, get_flapi_tag(), read_manifest(), tagged_examples(), Run the full example server

### Community 31 - ".__str__"
Cohesion: 0.11
Nodes (3): _jump_to_dropdown(), _stream_startup(), _theme_toggle_button()

### Community 32 - "Endpoint"
Cohesion: 0.13
Nodes (5): Endpoint, error_page(), FlaskEndpoint, wrap_flask_func(), inner_func()

### Community 34 - "setup_proxy.py"
Cohesion: 0.24
Nodes (7): download(), executable(), _local_config(), main(), platform_key(), prepare(), set_user()

### Community 35 - "routing.py"
Cohesion: 0.13
Nodes (7): Server-generated reports, extract_variables_from_address(), get_example_sources(), get_url_dict(), prepare_asset_url(), prepare_route(), prepare_url()

### Community 37 - "FlapiPage"
Cohesion: 0.21
Nodes (3): DashComponent, FlapiForwardPage, FlapiPage

### Community 38 - "file_host.py"
Cohesion: 0.25
Nodes (8): _Asset, _document(), _listing(), markdown_endpoint(), _NotFound, _resolve(), _root(), _serve()

### Community 39 - "setup_project.py"
Cohesion: 0.25
Nodes (7): create_directory(), _create_empty(), create_file(), _create_starter(), _install_assets(), main(), setup_project()

### Community 40 - "Details"
Cohesion: 0.12
Nodes (16): 10. Local Caddy setup, 11. Collaborative editing, 12. Deployment, 1. Live feed reliability, 2. Table verification, 3. Single-user editing, 4. Live dashboards, 5. Downloads (+8 more)

### Community 44 - "Explore the Flapi example server"
Cohesion: 0.14
Nodes (11): Ask for five rows, Call a Flapi API from Python, Cloudflare Access, Other gateways, Start with Requests, Call the server from Python, Explore the Flapi example server, Publish a page of your own (+3 more)

### Community 45 - "verification.py"
Cohesion: 0.22
Nodes (5): Optional live table verification, _canonical(), frame_checksum(), frame_records(), _wire_value()

### Community 46 - "watchStream"
Cohesion: 0.29
Nodes (12): frameChecksum(), watchStream(), accept(), drain(), expired(), freeze(), interrupted(), processBatch() (+4 more)

### Community 47 - "yaml"
Cohesion: 0.24
Nodes (3): main(), main(), prepare()

### Community 51 - "_register_core_routes"
Cohesion: 0.20
Nodes (6): _register_core_routes(), serve(), register_markdown_endpoint(), _register(), register_markdown(), register_static()

### Community 52 - "InitializationError"
Cohesion: 0.27
Nodes (4): complete(), configure_assets(), latest_versions(), InitializationError

### Community 54 - "sharedEditor"
Cohesion: 0.36
Nodes (9): sharedEditor(), bind(), button(), receive(), record(), refresh(), render(), start() (+1 more)

### Community 55 - "setup_assets.py"
Cohesion: 0.27
Nodes (4): _download(), _extract_package(), main(), setup_assets()

### Community 56 - ".register_url"
Cohesion: 0.18
Nodes (4): register_api_endpoint(), register_endpoint_page(), register_url(), URLreg

### Community 59 - "Backend packages"
Cohesion: 0.20
Nodes (10): Backend packages, Dash integrations, Development environment, Install all three servers and Dash, Installing Ionbus Flapi, Recommended installation, Refresh the package graph before a release, Request behavior (+2 more)

### Community 60 - "subprocess"
Cohesion: 0.36
Nodes (4): ensure_links(), _is_submodule(), _link(), main()

### Community 62 - "pandas"
Cohesion: 0.36
Nodes (4): personal_grid(), personal_settings(), register(), who_am_i()

### Community 63 - "Deploy Flapi behind Caddy or Nginx"
Cohesion: 0.22
Nodes (9): Acceptance checks, Build and export with Podman, Deploy Flapi behind Caddy or Nginx, Local development, Native services and Proxmox LXC, One Compose file, two profiles, Optional Google accounts, Standalone OCI image (+1 more)

### Community 64 - "Real-Time Data Streaming"
Cohesion: 0.28
Nodes (7): Dynamic trees, EventStreamTypes, Live feed reliability, Pause and resume, Real-Time Data Streaming, Several live tabs, Synchronized dashboard updates

### Community 66 - "ionbus_utils_logging_utils"
Cohesion: 0.28
Nodes (3): api_error_function(), api_mirror_function(), initialize()

### Community 67 - "Grids/paged.py"
Cohesion: 0.42
Nodes (6): data(), export(), page(), paged_orders(), query(), records()

### Community 68 - "gridEditor"
Cohesion: 0.44
Nodes (7): gridEditor(), bind(), payload(), restore(), show(), submit(), syncButtons()

### Community 69 - "gridSettings"
Cohesion: 0.31
Nodes (6): gridSettings(), apply(), capture(), restoreFilters(), save(), unavailable()

### Community 73 - "Real-Time Data Streaming (SSE)"
Cohesion: 0.25
Nodes (4): Verified P&L, EventStreamTypes, Real-Time Data Streaming (SSE), FrameVerification

### Community 79 - "gridDownloads"
Cohesion: 0.40
Nodes (3): gridDownloads(), refresh(), selection()

### Community 80 - "Ionbus Flapi"
Cohesion: 0.33
Nodes (6): Copy the example server, Installation, Ionbus Flapi, Learn more, Quick start, Start with an empty server

### Community 82 - "Flapi development on Windows ARM64"
Cohesion: 0.40
Nodes (4): ARM64 Linux under WSL 2, Flapi development on Windows ARM64, Native Windows ARM64, Windows 11 x64 fallback

## Knowledge Gaps
- **33 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.
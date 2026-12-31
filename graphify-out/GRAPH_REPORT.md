# Graph Report - ionbus_flapi  (2026-12-31)

## Corpus Check
- 80 files · ~78,648 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1483 nodes · 2698 edges · 95 communities (67 shown, 28 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 261 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Flapi examples
- Ionbus Flapi reference
- FrameComponent
- LiveData/endpoints.py
- pandas
- Flapi - AI Assistant Guide
- MarkdownComponent
- Container
- spreadsheet.py
- response.py
- FormComponent
- shutdown.py
- Layout/endpoints.py
- Endpoint
- AuthenticationError
- app.py
- pathlib
- jobs.py
- example_project.py
- EventStreamManager
- Forms/endpoints.py
- HTTPRequest
- Flapi design notes
- dataframe.py
- create_date_range_slider
- BaseComponent
- .__str__
- EventStream
- file_host.py
- setup_proxy.py
- _DownloadBody
- FlapiApp
- examples/README.md
- FlapiPage
- ExampleSources
- build
- setup_project.py
- Details
- initialize
- reports.py
- config.py
- example_sources.py
- verification.py
- watchStream
- routing.py
- re
- _run_and_verify_proxy
- .register_url
- startup.py
- _css_style
- InitializationError
- workers.py
- sharedEditor
- setup_assets.py
- .custom_404_handler
- Plots/endpoints.py
- DailyData/endpoints.py
- Backend packages
- subprocess
- FastAPIFlapiApp
- RobynFlapiApp
- assets.py
- Deploy Flapi behind Caddy or Nginx
- request.py
- NoContextError
- Real-Time Data Streaming
- EventStreamTypes
- Grids/paged.py
- gridEditor
- gridSettings
- DashPool
- FlaskRoutingProvider
- _register
- text.py
- Real-Time Data Streaming (SSE)
- prepare_url
- register_api_endpoint
- .serve
- require_json_post
- RoutingProvider
- identity.py
- gridDownloads
- Ionbus Flapi
- create_static_files
- Flapi development on Windows ARM64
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
- `FrameComponent` --references--> `FrameComponent`  [INFERRED]
  readme_ai.md → components/dataframe.py
- `How the views stay in sync` --references--> `FormComponent`  [INFERRED]
  examples/README.md → components/form.py
- `Components` --references--> `FrameComponent`  [INFERRED]
  REFERENCE.md → components/dataframe.py
- `Components` --references--> `FormComponent`  [INFERRED]
  REFERENCE.md → components/form.py

## Import Cycles
- None detected.

## Communities (95 total, 28 thin omitted)

### Community 0 - "Flapi examples"
Cohesion: 0.05
Nodes (26): PagedFrameComponent, Positions, SharedGrid, snapshot(), Background reports, Call the APIs from Python, Change one setting, Compare Bob and George (+18 more)

### Community 1 - "Ionbus Flapi reference"
Cohesion: 0.06
Nodes (25): 1. Create a Config File, 2. Create an Endpoint Module, 3. Create the Main App, 4. Run, Build a server by hand, Config, Create a starter project, Create an empty server (+17 more)

### Community 2 - "FrameComponent"
Cohesion: 0.06
Nodes (15): cleanup_frame_values_for_js(), ClickHook, FrameComponent, get_javascript_aggregation(), guess_width_for_column(), _normalize_column_hooks(), _settings_names(), _validate_hooks() (+7 more)

### Community 3 - "LiveData/endpoints.py"
Cohesion: 0.07
Nodes (21): Dashboard, dynamic_tree(), initialize(), l2_book_endpoint(), live_plots_endpoint(), live_prices_endpoint(), live_tree_endpoint(), _on_subscribe() (+13 more)

### Community 4 - "pandas"
Cohesion: 0.09
Nodes (19): _build_report(), downloads(), full_report(), orders(), edit_positions(), save_positions(), color_grid_endpoint(), dataframe_endpoint() (+11 more)

### Community 5 - "Flapi - AI Assistant Guide"
Cohesion: 0.05
Nodes (39): Anti-Patterns to Avoid, API Endpoints, Auto-Refresh, Bundled example code, ColumnsContainer, Common Patterns, Component Reference, Conditional Content (+31 more)

### Community 6 - "MarkdownComponent"
Cohesion: 0.06
Nodes (19): MarkdownComponent, get_app_name(), Ask for five rows, Call a Flapi API from Python, Cloudflare Access, Other gateways, Start with Requests, Which endpoint should I call? (+11 more)

### Community 7 - "Container"
Cohesion: 0.08
Nodes (10): HtmlComponent, ImageComponent, PlotlyComponent, ColumnsContainer, component_factory(), component_ready_js(), Container, Automatic Type Conversion (+2 more)

### Community 8 - "spreadsheet.py"
Cohesion: 0.09
Nodes (16): API Endpoints, Cookies, Core Concepts, Dependent choices in JavaScript forms, FlapiPage, Forms, Layouts with ColumnsContainer, Local proxy and identity (+8 more)

### Community 9 - "response.py"
Cohesion: 0.11
Nodes (4): BaseEndpointResponse, _BytesResponse, EventStreamResponse, RedirectResponse

### Community 10 - "FormComponent"
Cohesion: 0.12
Nodes (3): FormComponent, FormElement, is_form_update()

### Community 11 - "shutdown.py"
Cohesion: 0.10
Nodes (12): Data initialization, begin_shutdown(), _get_client_addr(), get_shutdown_event(), is_shutting_down(), register_shutdown_callback(), request_shutdown(), _run_shutdown_callbacks() (+4 more)

### Community 12 - "Layout/endpoints.py"
Cohesion: 0.13
Nodes (11): _cleanup_layout_cache(), click_target_endpoint(), clickhooks_endpoint(), complicated_layout_endpoint(), _fake_history(), initialize(), markdown_endpoint(), simple_layout_endpoint() (+3 more)

### Community 13 - "Endpoint"
Cohesion: 0.10
Nodes (7): FlapiEnum, Endpoint, error_page(), FastAPIEndpoint, FlaskEndpoint, wrap_fastapi_func(), inner_func()

### Community 14 - "AuthenticationError"
Cohesion: 0.11
Nodes (8): check_flask_proxy(), checked_headers(), FastAPIProxy, _verify(), AuthenticationError, BadAccessError, handle(), _dispatch()

### Community 15 - "app.py"
Cohesion: 0.12
Nodes (10): _api_guide(), _check_multipart(), _file_chunks(), _guide_url(), _index_heading(), _index_intro(), _index_page(), _register_core_routes() (+2 more)

### Community 16 - "pathlib"
Cohesion: 0.11
Nodes (4): api_error_function(), api_mirror_function(), initialize(), register()

### Community 17 - "jobs.py"
Cohesion: 0.13
Nodes (6): Job, JobError, JobStore, progress(), JobUnavailable, Background reports

### Community 18 - "example_project.py"
Cohesion: 0.17
Nodes (11): _action(), _apply(), _bundle(), _check_path(), _check_writable(), create_example(), _digest(), _publish() (+3 more)

### Community 20 - "Forms/endpoints.py"
Cohesion: 0.13
Nodes (9): account_report(), _sample_positions(), ai_chat_emulator(), chat_function(), compare_options(), _contracts(), formatted_question_and_response_html(), suggest_options() (+1 more)

### Community 21 - "HTTPRequest"
Cohesion: 0.13
Nodes (4): _get_any_from_dict(), HTTPRequest, set_request_context(), Identity and access

### Community 22 - "Flapi design notes"
Cohesion: 0.09
Nodes (22): Acceptance tests, Acceptance tests for E4 and V1, Background work, Baseline at `5cfe473`, Collaborative editing, Deployment, Downloads, Dynamic trees (+14 more)

### Community 24 - "create_date_range_slider"
Cohesion: 0.11
Nodes (9): create_date_range_slider(), dash_app1_set_callbacks(), update_output(), date_to_epoch_days(), epoch_days_to_date(), flask_dash(), initialize(), interesting_dates() (+1 more)

### Community 26 - ".__str__"
Cohesion: 0.11
Nodes (3): _jump_to_dropdown(), _stream_startup(), _theme_toggle_button()

### Community 28 - "file_host.py"
Cohesion: 0.22
Nodes (9): _Asset, _document(), has_static_file(), _listing(), markdown_endpoint(), _NotFound, _resolve(), _root() (+1 more)

### Community 29 - "setup_proxy.py"
Cohesion: 0.24
Nodes (7): download(), executable(), _local_config(), main(), platform_key(), prepare(), set_user()

### Community 30 - "_DownloadBody"
Cohesion: 0.15
Nodes (4): _attachment_headers(), _DownloadBody, StreamDownloadResponse, stream_response()

### Community 32 - "examples/README.md"
Cohesion: 0.26
Nodes (3): Features and examples, Flapi backlog, Reliability and compatibility

### Community 33 - "FlapiPage"
Cohesion: 0.19
Nodes (3): DashComponent, FlapiForwardPage, FlapiPage

### Community 35 - "build"
Cohesion: 0.21
Nodes (5): build(), DailyData, restore(), schedule(), Snapshot

### Community 36 - "setup_project.py"
Cohesion: 0.25
Nodes (7): create_directory(), _create_empty(), create_file(), _create_starter(), _install_assets(), main(), setup_project()

### Community 37 - "Details"
Cohesion: 0.12
Nodes (16): 10. Local Caddy setup, 11. Collaborative editing, 12. Deployment, 1. Live feed reliability, 2. Table verification, 3. Single-user editing, 4. Live dashboards, 5. Downloads (+8 more)

### Community 38 - "initialize"
Cohesion: 0.16
Nodes (9): actual_chat_js_form(), fake_chat_form(), form_only_submit(), forward_page(), html_form(), initialize(), js_form(), option_form() (+1 more)

### Community 39 - "reports.py"
Cohesion: 0.30
Nodes (12): owner(), register(), download(), lookup(), result(), status(), submit(), report() (+4 more)

### Community 40 - "config.py"
Cohesion: 0.18
Nodes (5): get_config(), get_group_config(), _initializing_config(), set_app_name(), set_config()

### Community 41 - "example_sources.py"
Cohesion: 0.18
Nodes (4): get_flapi_tag(), read_manifest(), tagged_examples(), Run the full example server

### Community 42 - "verification.py"
Cohesion: 0.22
Nodes (5): Optional live table verification, _canonical(), frame_checksum(), frame_records(), _wire_value()

### Community 43 - "watchStream"
Cohesion: 0.29
Nodes (12): frameChecksum(), watchStream(), accept(), drain(), expired(), freeze(), interrupted(), processBatch() (+4 more)

### Community 44 - "routing.py"
Cohesion: 0.17
Nodes (4): extract_variables_from_address(), get_example_sources(), get_url_dict(), register_endpoint_group()

### Community 45 - "re"
Cohesion: 0.23
Nodes (3): main(), main(), prepare()

### Community 47 - "_run_and_verify_proxy"
Cohesion: 0.18
Nodes (7): _get_any_from_dict(), _run_and_verify_proxy(), wrap_flask_func(), inner_func(), wrap_robyn_func(), dispatch(), inner_func()

### Community 48 - ".register_url"
Cohesion: 0.18
Nodes (4): Server-generated reports, prepare_route(), register_endpoint(), URLreg

### Community 50 - "startup.py"
Cohesion: 0.29
Nodes (4): load(), register(), initialize_prices(), save()

### Community 52 - "InitializationError"
Cohesion: 0.24
Nodes (4): initialize(), _prepare_config(), InitializationError, configure_proxy()

### Community 53 - "workers.py"
Cohesion: 0.25
Nodes (5): _module_context(), _start_data(), refresh(), run(), schedule()

### Community 54 - "sharedEditor"
Cohesion: 0.36
Nodes (9): sharedEditor(), bind(), button(), receive(), record(), refresh(), render(), start() (+1 more)

### Community 55 - "setup_assets.py"
Cohesion: 0.27
Nodes (4): _download(), _extract_package(), main(), setup_assets()

### Community 58 - "DailyData/endpoints.py"
Cohesion: 0.27
Nodes (4): initialize(), initialize_data(), positions(), refresh_quotes()

### Community 59 - "Backend packages"
Cohesion: 0.20
Nodes (10): Backend packages, Dash integrations, Development environment, Install all three servers and Dash, Installing Ionbus Flapi, Recommended installation, Refresh the package graph before a release, Request behavior (+2 more)

### Community 60 - "subprocess"
Cohesion: 0.36
Nodes (4): ensure_links(), _is_submodule(), _link(), main()

### Community 62 - "RobynFlapiApp"
Cohesion: 0.25
Nodes (3): RobynFlapiApp, watch_shutdown(), register_static()

### Community 63 - "assets.py"
Cohesion: 0.33
Nodes (3): complete(), configure_assets(), latest_versions()

### Community 65 - "Deploy Flapi behind Caddy or Nginx"
Cohesion: 0.22
Nodes (9): Acceptance checks, Build and export with Podman, Deploy Flapi behind Caddy or Nginx, Local development, Native services and Proxmox LXC, One Compose file, two profiles, Optional Google accounts, Standalone OCI image (+1 more)

### Community 67 - "NoContextError"
Cohesion: 0.28
Nodes (3): FlapiError, NoContextError, NotInitializedError

### Community 68 - "Real-Time Data Streaming"
Cohesion: 0.28
Nodes (7): Dynamic trees, EventStreamTypes, Live feed reliability, Pause and resume, Real-Time Data Streaming, Several live tabs, Synchronized dashboard updates

### Community 70 - "Grids/paged.py"
Cohesion: 0.42
Nodes (6): data(), export(), page(), paged_orders(), query(), records()

### Community 71 - "gridEditor"
Cohesion: 0.44
Nodes (7): gridEditor(), bind(), payload(), restore(), show(), submit(), syncButtons()

### Community 72 - "gridSettings"
Cohesion: 0.31
Nodes (6): gridSettings(), apply(), capture(), restoreFilters(), save(), unavailable()

### Community 75 - "_register"
Cohesion: 0.25
Nodes (4): get_flapi(), register_markdown_endpoint(), _register(), register_markdown()

### Community 78 - "Real-Time Data Streaming (SSE)"
Cohesion: 0.25
Nodes (4): Verified P&L, EventStreamTypes, Real-Time Data Streaming (SSE), FrameVerification

### Community 79 - "prepare_url"
Cohesion: 0.25
Nodes (3): FastAPIRoutingProvider, prepare_asset_url(), prepare_url()

### Community 80 - "register_api_endpoint"
Cohesion: 0.25
Nodes (3): register_api_endpoint(), register_endpoint_page(), register_url()

### Community 82 - "require_json_post"
Cohesion: 0.29
Nodes (5): Collaborative grid saves, _JsonRejection, require_json_post(), checked(), Local Caddy example

### Community 84 - "identity.py"
Cohesion: 0.53
Nodes (4): personal_grid(), personal_settings(), register(), who_am_i()

### Community 85 - "gridDownloads"
Cohesion: 0.40
Nodes (3): gridDownloads(), refresh(), selection()

### Community 86 - "Ionbus Flapi"
Cohesion: 0.33
Nodes (6): Copy the example server, Installation, Ionbus Flapi, Learn more, Quick start, Start with an empty server

### Community 88 - "Flapi development on Windows ARM64"
Cohesion: 0.40
Nodes (4): ARM64 Linux under WSL 2, Flapi development on Windows ARM64, Native Windows ARM64, Windows 11 x64 fallback

## Knowledge Gaps
- **28 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.
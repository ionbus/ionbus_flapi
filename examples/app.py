"""app.py

Main entry point for running the Example Flapi Server.
"""

from __future__ import annotations

import sys
from pathlib import Path

from ionbus_flapi import (
    get_flapi,
    initialize,
    register_endpoint_group,
    routing,
    serve,
)
from ionbus_flapi.example_sources import ExampleSources


# Endpoint imports need an initialized backend, including the Dash check.
# ruff: noqa: PLC0415
def register_examples() -> None:
    """Load the example groups after the server has been initialized."""
    routing.ROUTING_PROVIDER.example_sources = ExampleSources(
        Path(__file__).parent
    )
    #################################
    # import endpoint modules here ##
    #################################
    import APIs.endpoints
    import DailyData.endpoints
    import Forms.endpoints
    import Grids.endpoints
    import Layout.endpoints
    import LiveData.endpoints
    import Plots.endpoints

    ##########################################
    # Call initialization of endpoints here ##
    ##########################################
    register_endpoint_group(
        APIs.endpoints.initialize,
        APIs.endpoints.MODULE_NAME,
        APIs.endpoints.HTML_DESCRIPTION,
    )
    register_endpoint_group(
        DailyData.endpoints.initialize,
        DailyData.endpoints.MODULE_NAME,
        DailyData.endpoints.HTML_DESCRIPTION,
        initialize_data=DailyData.endpoints.initialize_data,
    )
    register_endpoint_group(
        Forms.endpoints.initialize,
        Forms.endpoints.MODULE_NAME,
        Forms.endpoints.HTML_DESCRIPTION,
    )
    register_endpoint_group(
        Grids.endpoints.initialize,
        Grids.endpoints.MODULE_NAME,
        Grids.endpoints.HTML_DESCRIPTION,
    )
    register_endpoint_group(
        Layout.endpoints.initialize,
        Layout.endpoints.MODULE_NAME,
        Layout.endpoints.HTML_DESCRIPTION,
    )
    register_endpoint_group(
        LiveData.endpoints.initialize,
        LiveData.endpoints.MODULE_NAME,
        LiveData.endpoints.HTML_DESCRIPTION,
    )
    register_endpoint_group(
        Plots.endpoints.initialize,
        Plots.endpoints.MODULE_NAME,
        Plots.endpoints.HTML_DESCRIPTION,
    )
    if get_flapi().supports_dash:
        import Dash.endpoints

        register_endpoint_group(
            Dash.endpoints.initialize,
            Dash.endpoints.MODULE_NAME,
            Dash.endpoints.HTML_DESCRIPTION,
        )


if __name__ == "__main__":
    if len(sys.argv) < 2:  # noqa: PLR2004
        raise RuntimeError("Must provide .yaml config file")
    config_name = sys.argv[1]
    initialize(config_name)

    register_examples()
    serve()

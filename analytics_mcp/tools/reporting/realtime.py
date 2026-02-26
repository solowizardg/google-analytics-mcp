# Copyright 2025 Google LLC All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tools for running realtime reports using the Data API."""

from typing import Any, Dict, List

from analytics_mcp.coordinator import mcp
from analytics_mcp.tools.utils import (
    construct_property_rn,
    create_data_api_client,
    proto_to_dict,
    execute_api_with_token_retry,
    get_site_and_tenant_from_context,
)
from mcp.server.fastmcp import Context
from analytics_mcp.tools.reporting.models import (
    DimensionFilter,
    MetricFilter,
    OrderBy,
)
from google.analytics import data_v1beta


def _run_realtime_report_description() -> str:
    """Returns the description for the `run_realtime_report` tool."""
    return f"""
          {run_realtime_report.__doc__}

          ## Hints for arguments

          ### Hints for `dimensions`

          The `dimensions` list must consist of valid Data API dimensions.
          Use `get_analytics_metadata` to retrieve the full list of available
          dimensions for the property, and look for Realtime-supported dimensions.

          ### Hints for `metrics`

          The `metrics` list must consist of valid Data API metrics.
          Use `get_analytics_metadata` to retrieve the full list of available
          metrics for the property. Note that Realtime reports have specific metric support.
"""


async def run_realtime_report(
    property_id: int | str,
    dimensions: List[str],
    metrics: List[str],
    dimension_filter: DimensionFilter = None,
    metric_filter: MetricFilter = None,
    order_bys: List[OrderBy] = None,
    limit: int = None,
    offset: int = None,
    return_property_quota: bool = False,
    ctx: Context = None,
) -> Dict[str, Any]:
    """Runs a Google Analytics Data API realtime report.

    See
    https://developers.google.com/analytics/devguides/reporting/data/v1/realtime-basics
    for more information.

    Args:
        property_id: The Google Analytics property ID.
        dimensions: A list of dimensions to include in the report. Dimensions must be realtime dimensions.
        metrics: A list of metrics to include in the report. Metrics must be realtime metrics.
        dimension_filter: Filter for dimensions.
        metric_filter: Filter for metrics.
        order_bys: Sorting rules.
        limit: Max rows (default 10, max 250000).
        offset: Row offset for pagination.
        return_property_quota: Whether to return realtime property quota in the response.
    
    site_id 和 tenant_id 会从请求的 header 中自动获取（X-Site-Id 和 X-Tenant-Id）。
    """
    request = data_v1beta.RunRealtimeReportRequest(
        property=construct_property_rn(property_id),
        dimensions=[
            data_v1beta.Dimension(name=dimension) for dimension in dimensions
        ],
        metrics=[data_v1beta.Metric(name=metric) for metric in metrics],
        return_property_quota=return_property_quota,
    )

    if dimension_filter:
        request.dimension_filter = data_v1beta.FilterExpression(
            dimension_filter.model_dump(exclude_none=True)
        )

    if metric_filter:
        request.metric_filter = data_v1beta.FilterExpression(
            metric_filter.model_dump(exclude_none=True)
        )

    if order_bys:
        request.order_bys = [
            data_v1beta.OrderBy(order_by.model_dump(exclude_none=True)) 
            for order_by in order_bys
        ]

    if limit:
        request.limit = limit
    if offset:
        request.offset = offset

    site_id, tenant_id = get_site_and_tenant_from_context(ctx)
    
    async def _call_api():
        client = create_data_api_client(site_id=site_id, tenant_id=tenant_id)
        return await client.run_realtime_report(request)
    
    response = await execute_api_with_token_retry(_call_api, site_id=site_id, tenant_id=tenant_id)
    return proto_to_dict(response)


# The `run_realtime_report` tool requires a more complex description that's generated at
# runtime. Uses the `add_tool` method instead of an annnotation since `add_tool`
# provides the flexibility needed to generate the description while also
# including the `run_realtime_report` method's docstring.
mcp.add_tool(
    run_realtime_report,
    title="Run a Google Analytics realtime report using the Data API",
    description=_run_realtime_report_description(),
)

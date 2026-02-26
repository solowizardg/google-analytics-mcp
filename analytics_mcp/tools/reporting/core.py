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

"""Tools for running core reports using the Data API."""

from typing import Any, Dict, List

from analytics_mcp.coordinator import mcp
from analytics_mcp.tools.reporting.models import (
    DateRange,
    DimensionFilter,
    MetricFilter,
    OrderBy,
    Pivot,
)
from analytics_mcp.tools.utils import (
    construct_property_rn,
    create_data_api_client,
    proto_to_dict,
    execute_api_with_token_retry,
    get_site_and_tenant_from_context,
)
from mcp.server.fastmcp import Context
from google.analytics import data_v1beta


def _run_report_description() -> str:
    """Returns the description for the `run_report` tool."""
    return f"""
          {run_report.__doc__}

          ### Hints for `dimensions`

          The `dimensions` list must consist of valid Data API dimensions.
          Use `get_analytics_metadata` to retrieve the full list of available
          dimensions (both standard and custom) for the property.

          ### Hints for `metrics`

          The `metrics` list must consist of valid Data API metrics.
          Use `get_analytics_metadata` to retrieve the full list of available
          metrics (both standard and custom) for the property.
          """


async def run_report(
    property_id: int | str,
    date_ranges: List[DateRange],
    dimensions: List[str],
    metrics: List[str],
    dimension_filter: DimensionFilter = None,
    metric_filter: MetricFilter = None,
    order_bys: List[OrderBy] = None,
    limit: int = None,
    offset: int = None,
    currency_code: str = None,
    return_property_quota: bool = False,
    ctx: Context = None,
) -> Dict[str, Any]:
    """Runs a Google Analytics Data API report.

    Args:
        property_id: The Google Analytics property ID (e.g., 'properties/123456' or 123456).
        date_ranges: List of date ranges.
        dimensions: List of dimension names (e.g., 'eventName').
        metrics: List of metric names (e.g., 'eventCount').
        dimension_filter: Filter for dimensions.
        metric_filter: Filter for metrics.
        order_bys: Sorting rules.
        limit: Max rows (default 10, max 250000).
        offset: Row offset for pagination.
        currency_code: Currency code (ISO 4217).
        return_property_quota: If true, returns quota usage.
    
    site_id 和 tenant_id 会从请求的 header 中自动获取（X-Site-Id 和 X-Tenant-Id）。
    """
    request = data_v1beta.RunReportRequest(
        property=construct_property_rn(property_id),
        dimensions=[
            data_v1beta.Dimension(name=dimension) for dimension in dimensions
        ],
        metrics=[data_v1beta.Metric(name=metric) for metric in metrics],
        date_ranges=[
            data_v1beta.DateRange(dr.model_dump(exclude_none=True))
            for dr in date_ranges
        ],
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
    if currency_code:
        request.currency_code = currency_code

    site_id, tenant_id = get_site_and_tenant_from_context(ctx)
    
    async def _call_api():
        client = create_data_api_client(site_id=site_id, tenant_id=tenant_id)
        return await client.run_report(request)
    
    response = await execute_api_with_token_retry(_call_api, site_id=site_id, tenant_id=tenant_id)

    return proto_to_dict(response)



def _run_pivot_report_description() -> str:
    """Returns the description for the `run_pivot_report` tool."""
    return f"""
          {run_pivot_report.__doc__}

          ### Hints for `dimensions`

          The `dimensions` list must consist of valid Data API dimensions.
          Use `get_analytics_metadata` to retrieve the full list of available
          dimensions (standard and custom) for the property.

          ### Hints for `metrics`

          The `metrics` list must consist of valid Data API metrics.
          Use `get_analytics_metadata` to retrieve the full list of available
          metrics (standard and custom) for the property.
          """


def _check_report_compatibility_description() -> str:
    """Returns the description for the `check_report_compatibility` tool."""
    return f"""
          {check_report_compatibility.__doc__}

          This tool has the same arguments as `run_report`.
          Use this tool to verify if a combination of dimensions and metrics is valid
          before calling `run_report`, or to debug a 400 error from `run_report`.

          ## Hints for arguments
          
          See `run_report` hints.
          """


async def check_report_compatibility(
    property_id: int | str,
    date_ranges: List[DateRange],
    dimensions: List[str],
    metrics: List[str],
    dimension_filter: DimensionFilter = None,
    metric_filter: MetricFilter = None,
    order_bys: List[OrderBy] = None,
    ctx: Context = None,
) -> Dict[str, Any]:
    """Checks if a report request is compatible with the GA4 Data API.

    Use this to validate dimensions and metrics combinations.

    Args:
        property_id: The Google Analytics property ID.
        date_ranges: List of date ranges (accepted for API consistency but not used by CheckCompatibilityRequest).
        dimensions: List of dimension names.
        metrics: List of metric names.
        dimension_filter: Filter for dimensions.
        metric_filter: Filter for metrics.
        order_bys: Sorting rules (accepted for API consistency but not used by CheckCompatibilityRequest).
    
    site_id 和 tenant_id 会从请求的 header 中自动获取（X-Site-Id 和 X-Tenant-Id）。
    """
    request = data_v1beta.CheckCompatibilityRequest(
        property=construct_property_rn(property_id),
        dimensions=[
            data_v1beta.Dimension(name=dimension) for dimension in dimensions
        ],
        metrics=[data_v1beta.Metric(name=metric) for metric in metrics],
    )

    if dimension_filter:
        request.dimension_filter = data_v1beta.FilterExpression(
            dimension_filter.model_dump(exclude_none=True)
        )

    if metric_filter:
        request.metric_filter = data_v1beta.FilterExpression(
            metric_filter.model_dump(exclude_none=True)
        )

    # Note: CheckCompatibilityRequest does not support date_ranges or order_bys
    # These parameters are accepted in the function signature for consistency
    # with run_report, but are not used in the compatibility check.

    site_id, tenant_id = get_site_and_tenant_from_context(ctx)
    
    async def _call_api():
        client = create_data_api_client(site_id=site_id, tenant_id=tenant_id)
        return await client.check_compatibility(request)
    
    response = await execute_api_with_token_retry(_call_api, site_id=site_id, tenant_id=tenant_id)

    return proto_to_dict(response)


async def run_pivot_report(
    property_id: int | str,
    date_ranges: List[DateRange],
    pivots: List[Pivot],
    dimensions: List[str] = None,
    metrics: List[str] = None,
    dimension_filter: DimensionFilter = None,
    metric_filter: MetricFilter = None,
    currency_code: str = None,
    return_property_quota: bool = False,
    ctx: Context = None,
) -> Dict[str, Any]:
    """Runs a Google Analytics Pivot Report.

    Pivot reports allow you to explore data in a multi-dimensional table.
    They are more advanced than standard reports and are useful for comparing
    metrics across two or more dimensions (e.g., comparing user activity by
    'city' across different 'browser' types).

    Args:
        property_id: The Google Analytics property ID.
        date_ranges: List of date ranges.
        pivots: List of Pivot definitions. Each pivot defines a set of dimensions to display as columns or rows.
        dimensions: List of dimension names. Required if referenced by pivots.
        metrics: List of metric names.
        dimension_filter: Filter for dimensions.
        metric_filter: Filter for metrics.
        currency_code: Currency code (ISO 4217).
        return_property_quota: If true, returns quota usage.
    
    site_id 和 tenant_id 会从请求的 header 中自动获取（X-Site-Id 和 X-Tenant-Id）。
    """
    request = data_v1beta.RunPivotReportRequest(
        property=construct_property_rn(property_id),
        date_ranges=[
            data_v1beta.DateRange(dr.model_dump(exclude_none=True))
            for dr in date_ranges
        ],
        pivots=[
            data_v1beta.Pivot(p.model_dump(exclude_none=True)) for p in pivots
        ],
        return_property_quota=return_property_quota,
    )
    
    if dimensions:
        request.dimensions = [
            data_v1beta.Dimension(name=dimension) for dimension in dimensions
        ]
        
    if metrics:
        request.metrics = [data_v1beta.Metric(name=metric) for metric in metrics]

    if dimension_filter:
        request.dimension_filter = data_v1beta.FilterExpression(
            dimension_filter.model_dump(exclude_none=True)
        )

    if metric_filter:
        request.metric_filter = data_v1beta.FilterExpression(
            metric_filter.model_dump(exclude_none=True)
        )

    if currency_code:
        request.currency_code = currency_code

    site_id, tenant_id = get_site_and_tenant_from_context(ctx)
    
    async def _call_api():
        client = create_data_api_client(site_id=site_id, tenant_id=tenant_id)
        return await client.run_pivot_report(request)
    
    response = await execute_api_with_token_retry(_call_api, site_id=site_id, tenant_id=tenant_id)

    return proto_to_dict(response)

mcp.add_tool(
    run_report,
    title="Run a Google Analytics Data API report using the Data API",
    description=_run_report_description(),
)

mcp.add_tool(
    run_pivot_report,
    title="Run a Google Analytics Pivot Report",
    description=_run_pivot_report_description(),
)

mcp.add_tool(
    check_report_compatibility,
    title="Checks the compatibility of a report request",
    description=_check_report_compatibility_description(),
)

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

"""Metadata to provide context and hints for reporting tools."""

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





@mcp.tool(
    title="Retrieves ALL dimensions and metrics available for a property"
)
async def get_analytics_metadata(
    property_id: int | str,
    ctx: Context,
) -> Dict[str, List[Dict[str, Any]]]:
    """Returns the full list of dimensions and metrics available for the property.

    Use this tool to discover what data is available. It returns both
    standard GA4 dimensions/metrics AND custom definitions created by the user.

    Args:
        property_id: The Google Analytics property ID.
    
    site_id 和 tenant_id 会从请求的 header 中自动获取（X-Site-Id 和 X-Tenant-Id）。
    """
    site_id, tenant_id = get_site_and_tenant_from_context(ctx)
    
    async def _call_api():
        client = create_data_api_client(site_id=site_id, tenant_id=tenant_id)
        return await client.get_metadata(
            name=f"{construct_property_rn(property_id)}/metadata"
        )
    
    metadata = await execute_api_with_token_retry(_call_api, site_id=site_id, tenant_id=tenant_id)
    # Return everything so the AI has full visibility
    metrics = [proto_to_dict(metric) for metric in metadata.metrics]
    dimensions = [proto_to_dict(dimension) for dimension in metadata.dimensions]
    
    return {
        "dimensions": dimensions,
        "metrics": metrics,
    }

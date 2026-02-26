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

"""Common utilities used by the MCP server."""

from __future__ import annotations

import os
from typing import Any, Dict, Callable, TypeVar, Awaitable, Tuple

from google.analytics import admin_v1beta, data_v1beta, admin_v1alpha
from google.api_core.gapic_v1.client_info import ClientInfo
from google.oauth2 import credentials as oauth2_credentials
from importlib import metadata
import google.auth
import google.auth.exceptions
import google.api_core.exceptions
import proto

from analytics_mcp.exceptions import UnauthorizedError
from analytics_mcp.tools.platform import get_ga_token, refresh_ga_token
from mcp.server.fastmcp import Context

def get_site_and_tenant_from_context(ctx: Context) -> Tuple[str, str]:
    """从 MCP 请求的 header 中获取 site_id 和 tenant_id。
    
    Returns:
        (site_id, tenant_id) 元组
        
    Raises:
        ValueError: 如果 header 中缺少必要的字段
    """
    try:
        headers = {}
        try:
            request = ctx.request_context.request
            headers = getattr(request, "headers", None)
            if headers is None and hasattr(request, "__dict__"):
                # 某些情况下 headers 可能直接作为属性
                headers = getattr(request, "__dict__", {}).get("headers", {})
        except AttributeError:
            headers = {}
        
        if headers:
            site_id = (
                headers.get('X-Site-Id') or 
                headers.get('x-site-id') or 
                headers.get('X-SITE-ID')
            )
            tenant_id = (
                headers.get('X-Tenant-Id') or 
                headers.get('x-tenant-id') or 
                headers.get('X-TENANT-ID')
            )
            
            if site_id and tenant_id:
                return str(site_id), str(tenant_id)
        
        raise ValueError(
            "缺少必要的请求头：请确保请求中包含 X-Site-Id 和 X-Tenant-Id header。"
        )
    except Exception as e:
        # 其他异常
        raise ValueError(
            f"无法从请求上下文中获取 headers：{e}。"
            "请确保请求中包含 X-Site-Id 和 X-Tenant-Id header"
        )


def _get_package_version_with_fallback():
    """Returns the version of the package.

    Falls back to 'unknown' if the version can't be resolved.
    """
    try:
        return metadata.version("analytics-mcp")
    except Exception:
        return "unknown"


# Client information that adds a custom user agent to all API requests.
_CLIENT_INFO = ClientInfo(
    user_agent=f"analytics-mcp/{_get_package_version_with_fallback()}"
)

# Read-only scope for Analytics Admin API and Analytics Data API.
_READ_ONLY_ANALYTICS_SCOPE = (
    "https://www.googleapis.com/auth/analytics.readonly"
)

def _load_client_info_from_env() -> dict[str, Any]:
    """从环境变量中读取 client_id、client_secret、token_uri（若存在）。"""
    mapping = {
        "client_id": "GOOGLE_CLIENT_ID",
        "client_secret": "GOOGLE_CLIENT_SECRET",
        "token_uri": "GOOGLE_OAUTH_TOKEN_URI",
    }
    out = {}
    for target_key, env_key in mapping.items():
        value = os.getenv(env_key)
        if value:
            out[target_key] = value
    return out


def _load_client_info_from_adc_file() -> dict[str, Any]:
    """从 GOOGLE_APPLICATION_CREDENTIALS 指向的 ADC 文件中读取 client_id、client_secret、token_uri（若存在）。"""
    path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if not path or not os.path.isfile(path):
        return {}
    try:
        import json
        with open(path, "r") as f:
            data = json.load(f)
        out = {}
        for k in ("client_id", "client_secret", "token_uri"):
            if k in data and data[k]:
                out[k] = data[k]
        return out
    except Exception:
        return {}


def create_credentials_from_token_info(info: dict[str, Any]) -> google.auth.credentials.Credentials:
    """用平台返回的 token 信息（含 token、refresh_token、expiry 等）构造 OAuth2 Credentials。

    若 info 中缺少 client_id、client_secret、token_uri，会尝试从本地 ADC 文件补充，以支持 token 刷新。
    """
    # 至少需要 token/refresh_token/expiry；刷新需要 client_id、client_secret、token_uri
    base = dict(info)
    for k, v in _load_client_info_from_env().items():
        if not base.get(k):
            base[k] = v
    for k, v in _load_client_info_from_adc_file().items():
        if not base.get(k):
            base[k] = v
    if not base.get("scopes"):
        base["scopes"] = [_READ_ONLY_ANALYTICS_SCOPE]
    return oauth2_credentials.Credentials.from_authorized_user_info(
        base, scopes=base.get("scopes")
    )


def _create_credentials(
    site_id: str,
    tenant_id: str,
    force_refresh: bool = False
) -> google.auth.credentials.Credentials:
    """返回用于 GA 的凭据。

    从平台 API 拉取 token 并构造凭据。需要配置 PLATFORM_GA_TOKEN_URL 环境变量。

    Args:
        site_id: 站点 ID（必填）。
        tenant_id: 租户 ID（必填）。
        force_refresh: 是否强制从平台刷新 token（忽略缓存）。
    """
    if force_refresh:
        token_info = refresh_ga_token(site_id, tenant_id)
    else:
        token_info = get_ga_token(site_id, tenant_id)
    print(f"create_credentials: token_info={token_info}")
    return create_credentials_from_token_info(token_info)


T = TypeVar('T')

def _is_auth_error(exc: Exception) -> bool:
    """判断是否属于鉴权相关错误。

    识别 RefreshError、Unauthenticated，以及 gRPC 的 503 ServiceUnavailable
    且消息中含 invalid_grant/expired/revoked 的情形（token 过期或被撤销时常见）。
    """
    if isinstance(
        exc,
        (
            google.auth.exceptions.RefreshError,
            google.api_core.exceptions.Unauthenticated,
        ),
    ):
        return True
    # gRPC 在获取 metadata 失败时可能抛出 ServiceUnavailable，且消息中带有 invalid_grant
    if isinstance(exc, google.api_core.exceptions.ServiceUnavailable):
        msg = str(exc).lower()
        if "invalid_grant" in msg or "expired" in msg or "revoked" in msg:
            return True
    return False


async def execute_api_with_token_retry(
    api_call: Callable[[], Awaitable[T]],
    site_id: str,
    tenant_id: str,
) -> T:
    """执行 API 调用，如果遇到 token 失效错误则自动刷新 token 并重试。

    该函数提供自动重试机制：当 API 调用因 token 失效失败时，会从平台重新获取 token
    并自动重试一次。如果重试后仍然失败，说明 refresh token 已失效，需要用户重新认证。

    Args:
        api_call: 一个返回 Awaitable 的 API 调用函数。
        site_id: 站点 ID，用于刷新 token（必填）。
        tenant_id: 租户 ID，用于刷新 token（必填）。

    Returns:
        API 调用的结果。

    Raises:
        google.auth.exceptions.RefreshError: 如果重试后仍然失败，说明需要用户重新认证。
    """
    try:
        return await api_call()
    except Exception as first_error:
        if not _is_auth_error(first_error):
            raise

        try:
            # 刷新 token（这会更新缓存）
            refresh_ga_token(site_id, tenant_id)
        except Exception as refresh_error:
            raise UnauthorizedError(
                "OAuth Unauthorized",
                site_id=site_id,
                tenant_id=tenant_id,
            ) from refresh_error

        # 重试 API 调用
        try:
            return await api_call()
        except Exception as retry_error:
            if _is_auth_error(retry_error):
                raise UnauthorizedError(
                    "OAuth Unauthorized",
                    site_id=site_id,
                    tenant_id=tenant_id,
                ) from retry_error
            raise

def create_admin_api_client(
    site_id: str,
    tenant_id: str,
    force_refresh: bool = False,
) -> admin_v1beta.AnalyticsAdminServiceAsyncClient:
    """Returns a properly configured Google Analytics Admin API async client.

    使用平台 API 返回的 token 构造凭据。

    Args:
        site_id: 站点 ID（必填）。
        tenant_id: 租户 ID（必填）。
        force_refresh: 是否强制从平台刷新 token（忽略缓存）。
    """
    credentials = _create_credentials(site_id=site_id, tenant_id=tenant_id, force_refresh=force_refresh)
    return admin_v1beta.AnalyticsAdminServiceAsyncClient(
        client_info=_CLIENT_INFO,
        credentials=credentials,
    )


def create_data_api_client(
    site_id: str,
    tenant_id: str,
    force_refresh: bool = False,
) -> data_v1beta.BetaAnalyticsDataAsyncClient:
    """Returns a properly configured Google Analytics Data API async client.

    使用平台 API 返回的 token 构造凭据。

    Args:
        site_id: 站点 ID（必填）。
        tenant_id: 租户 ID（必填）。
        force_refresh: 是否强制从平台刷新 token（忽略缓存）。
    """
    credentials = _create_credentials(site_id=site_id, tenant_id=tenant_id, force_refresh=force_refresh)
    return data_v1beta.BetaAnalyticsDataAsyncClient(
        client_info=_CLIENT_INFO,
        credentials=credentials,
    )


def create_admin_alpha_api_client(
    site_id: str,
    tenant_id: str,
    force_refresh: bool = False,
) -> admin_v1alpha.AnalyticsAdminServiceAsyncClient:
    """Returns a properly configured Google Analytics Admin API (alpha) async client.

    使用平台 API 返回的 token 构造凭据。

    Args:
        site_id: 站点 ID（必填）。
        tenant_id: 租户 ID（必填）。
        force_refresh: 是否强制从平台刷新 token（忽略缓存）。
    """
    credentials = _create_credentials(site_id=site_id, tenant_id=tenant_id, force_refresh=force_refresh)
    return admin_v1alpha.AnalyticsAdminServiceAsyncClient(
        client_info=_CLIENT_INFO,
        credentials=credentials,
    )


def construct_property_rn(property_value: int | str) -> str:
    """Returns a property resource name in the format required by APIs."""
    property_num = None
    if isinstance(property_value, int):
        property_num = property_value
    elif isinstance(property_value, str):
        property_value = property_value.strip()
        if property_value.isdigit():
            property_num = int(property_value)
        elif property_value.startswith("properties/"):
            numeric_part = property_value.split("/")[-1]
            if numeric_part.isdigit():
                property_num = int(numeric_part)
    if property_num is None:
        raise ValueError(
            (
                f"Invalid property ID: {property_value}. "
                "A valid property value is either a number or a string starting "
                "with 'properties/' and followed by a number."
            )
        )

    return f"properties/{property_num}"


def proto_to_dict(obj: proto.Message) -> Dict[str, Any]:
    """Converts a proto message to a dictionary."""
    return type(obj).to_dict(
        obj, use_integers_for_enums=False, preserving_proto_field_name=True
    )


def proto_to_json(obj: proto.Message) -> str:
    """Converts a proto message to a JSON string."""
    return type(obj).to_json(obj, indent=None, preserving_proto_field_name=True)

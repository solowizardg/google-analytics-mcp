

"""通过平台 API 获取 GA 所用 token 参数的 MCP 工具。"""

from __future__ import annotations

from typing import Any, Dict
from datetime import datetime
from analytics_mcp.platform_token import (
    fetch_ga_tokens_from_platform,
)

# 内存缓存：使用 (site_id, tenant_id) 作为键
_token_cache: Dict[tuple[str, str], Dict[str, Any]] = {}


def _parse_expires_at_to_expiry_iso(expires_at: Any) -> str:
    """将平台返回的 expires_at 解析为 google-auth 需要的 expiry(ISO8601) 字符串。

    仅支持平台返回的空格格式：
    - "2026-01-29 03:48:14"（即 "%Y-%m-%d %H:%M:%S"）
    """
    if expires_at is None:
        raise ValueError("平台返回的 expires_at 为空")

    if not isinstance(expires_at, str):
        raise TypeError(f"不支持的 expires_at 类型: {type(expires_at)}，期望字符串")

    s = expires_at.strip()
    if not s:
        raise ValueError("平台返回的 expires_at 为空字符串")

    # 平台返回示例：2026-01-29 03:48:14
    dt = datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
    # 注意：google-auth 的 from_authorized_user_info 内部会按 "%Y-%m-%dT%H:%M:%S"
    # 解析 expiry，不能带 "+00:00" 这类时区后缀。
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


def _format_token_info(data: Dict[str, Any]) -> Dict[str, Any]:
    """将平台返回的 token 数据格式化为标准格式。
    
    Args:
        data: 平台 API 返回的原始数据。
        
    Returns:
        格式化后的 token 信息字典。
    """
    out: Dict[str, Any] = {
        "token": data.get("access_token"),
        "refresh_token": data.get("refresh_token"),
        "expiry": _parse_expires_at_to_expiry_iso(data.get("expires_at")),
        "scopes": data.get("scope"),
    }
    # out["token_uri"] = data.get("token_uri") or os.getenv("GOOGLE_OAUTH_TOKEN_URI")
    if data.get("client_id"):
        out["client_id"] = data.get("client_id")
    if data.get("client_secret"):
        out["client_secret"] = data.get("client_secret")
    if data.get("token_uri"):
        out["token_uri"] = data.get("token_uri")
    return out


def get_ga_token(
    site_id: str,
    tenant_id: str,
) -> Dict[str, Any]:
    """使用站点 ID 和租户 ID 向平台内部 API 请求，返回 Google Analytics 所需的 token 参数。

    需先配置环境变量 PLATFORM_GA_TOKEN_URL（如 https://platform.com/internal/ga/token）。
    平台 API 应支持 GET，查询参数为 site_id、tenant_id，返回 JSON 至少包含：
    token、refresh_token、expiry。
    可选返回 client_id、client_secret、token_uri 等，用于后续刷新 token。

    该函数会缓存 token 信息到内存中，如果缓存存在则直接返回，避免重复请求。

    Args:
        site_id: 站点 ID。
        tenant_id: 租户 ID。

    Returns:
        平台返回的 token 相关字段（通常含 token、refresh_token、expiry 等）。
        若未配置 PLATFORM_GA_TOKEN_URL，则返回错误说明。
    """
    cache_key = (site_id, tenant_id)
    
    # 检查缓存
    if cache_key in _token_cache:
        return _token_cache[cache_key]
    
    try:
        data = fetch_ga_tokens_from_platform(site_id, tenant_id)
        out = _format_token_info(data)
        
        # 保存到缓存
        _token_cache[cache_key] = out
        return out
    except Exception as e:
        print(f"get_ga_token: error={e}")
        raise e


def refresh_ga_token(
    site_id: str,
    tenant_id: str,
) -> Dict[str, Any]:
    """强制从平台 API 重新获取 GA token 参数，并更新内存缓存。

    该函数用于在 token 失效或授权被中止时，强制刷新 token。
    会忽略现有缓存，直接从平台获取最新的 token 信息并更新缓存。

    Args:
        site_id: 站点 ID。
        tenant_id: 租户 ID。

    Returns:
        平台返回的最新 token 相关字段（通常含 token、refresh_token、expiry 等）。
        若未配置 PLATFORM_GA_TOKEN_URL，则返回错误说明。
    """
    cache_key = (site_id, tenant_id)
    
    try:
        data = fetch_ga_tokens_from_platform(site_id, tenant_id)
        out = _format_token_info(data)
        
        # 强制更新缓存
        _token_cache[cache_key] = out
        
        return out
    except Exception as e:
        print(f"refresh_ga_token: error={e}")
        raise e

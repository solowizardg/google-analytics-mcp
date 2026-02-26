
"""从平台 API 根据 site_id、tenant_id 获取 GA 所用 token 参数。"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx

from .exceptions import UnauthorizedError

# 环境变量：平台 GA Token API 的完整 URL，例如 https://platform.com/internal/ga/token
# 若未设置，则从本地 ADC 文件读取 token 和 refresh_token。
PLATFORM_GA_TOKEN_URL_ENV = "PLATFORM_TOKEN_URL"

# 请求超时（秒）
_DEFAULT_TIMEOUT = 30.0


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _get_local_credentials_path() -> Path | None:
    """返回本地 ADC 文件路径：优先 GOOGLE_APPLICATION_CREDENTIALS，否则仓库根目录下的 application_default_credentials.json。"""
    path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if path and os.path.isfile(path):
        return Path(path)
    candidate = _repo_root() / "application_default_credentials.json"
    if candidate.exists():
        return candidate
    return None


def _load_ga_tokens_from_local_file() -> dict[str, Any]:
    """从本地 ADC 文件读取 token、refresh_token 等，返回与平台 API 相同结构的字典。

    Returns:
        至少含 access_token, refresh_token, expires_at, scope；可含 client_id、client_secret、token_uri 等。

    Raises:
        ValueError: 未找到文件或文件缺少必要字段。
    """
    path = _get_local_credentials_path()
    if not path:
        raise ValueError(
            "未配置平台 Token API 且未找到本地凭证文件：请设置环境变量 "
            f"{PLATFORM_GA_TOKEN_URL_ENV}，或设置 GOOGLE_APPLICATION_CREDENTIALS / 在仓库根目录放置 application_default_credentials.json"
        )
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"本地凭证文件格式错误：期望 JSON 对象，得到 {type(data)}")
    # 本地 ADC 使用 token / expiry / scopes，与平台 API 的 access_token / expires_at / scope 对齐
    token = data.get("token")
    refresh_token = data.get("refresh_token")
    expiry = data.get("expiry")
    scopes = data.get("scopes")
    if not token or not refresh_token:
        raise ValueError("本地凭证文件缺少必要字段：需要 token（或 access_token）与 refresh_token")
    if not expiry:
        raise ValueError("本地凭证文件缺少必要字段：需要 expiry（或 expires_at）")
    # 将 ISO 格式的 expiry（如 2026-01-30T03:33:00Z）转为平台使用的 "YYYY-MM-DD HH:MM:SS"
    if isinstance(expiry, str) and "T" in expiry:
        expiry = expiry.replace("Z", "").replace("T", " ", 1)
        if "." in expiry:
            expiry = expiry.split(".")[0]
    out = {
        "access_token": token,
        "refresh_token": refresh_token,
        "expires_at": expiry if isinstance(expiry, str) else str(expiry),
        "scope": scopes,
    }
    for key in ("client_id", "client_secret", "token_uri"):
        if key in data and data[key]:
            out[key] = data[key]
    return out


def get_platform_ga_token_url() -> str | None:
    """返回配置的平台 token API URL，未配置则返回 None。"""
    return os.getenv(PLATFORM_GA_TOKEN_URL_ENV) or None


def fetch_ga_tokens_from_platform(
    site_id: str,
    tenant_id: str,
    *,
    timeout: float = _DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    """使用 site_id、tenant_id 请求平台 API，获取 GA 所需的 token 参数。

    若未设置 PLATFORM_TOKEN_URL，则从本地 ADC 文件（GOOGLE_APPLICATION_CREDENTIALS 或
    仓库根目录的 application_default_credentials.json）读取 token 和 refresh_token。

    请求方式：GET，查询参数为 site_id、tenant_id。
    期望响应为 JSON，且至少包含：token, refresh_token, expiry。
    若平台同时返回 client_id、client_secret、token_uri、scopes 等，会一并使用。

    Args:
        site_id: 站点 ID。
        tenant_id: 租户 ID。
        timeout: 请求超时秒数。

    Returns:
        形如 authorized_user 的字典，至少含 "access_token", "refresh_token", "expires_at"，
        可含 client_id、client_secret、token_uri、scopes 等。

    Raises:
        ValueError: 未配置且本地无凭证，或响应/文件缺少必要字段。
        UnauthorizedError: 平台返回的 token 数据为空，表示未授权或授权配置错误。
        httpx.HTTPError: 请求失败或非 2xx。
    """
    url = get_platform_ga_token_url()
    if not url:
        return _load_ga_tokens_from_local_file()

    with httpx.Client(timeout=timeout) as client:
        resp = client.get(url, headers={"X-Site-Id": site_id, "X-Tenant-Id": tenant_id})
        resp.raise_for_status()
        data = resp.json()

    if not isinstance(data, dict):
        raise ValueError(f"平台 API 返回格式错误：期望 JSON 对象，得到 {type(data)}")
    data = data.get("data", {})
    if not data:
        raise UnauthorizedError(
            "OAuth Unauthorized",
            site_id=site_id,
            tenant_id=tenant_id
        )
    for key in ("access_token", "refresh_token", "expires_at","scope"):
        if key not in data:
            raise ValueError(
                f"平台 API 返回缺少必要字段：当前缺少 {key}"
            )

    return dict(data)

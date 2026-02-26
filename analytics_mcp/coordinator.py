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

"""Module declaring the singleton MCP instance.

The singleton allows other modules to register their tools with the same MCP
server using `@mcp.tool` annotations, thereby 'coordinating' the bootstrapping
of the server.
"""

from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

# 默认允许的主机列表
_default_allowed_hosts = ["127.0.0.1:*", "localhost:*", "[::1]:*"]
_default_allowed_origins = ["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*"]

# 从环境变量读取额外允许的主机
_env_allowed_hosts = os.getenv("ANALYTICS_MCP_ALLOWED_HOSTS")
if _env_allowed_hosts:
    # 解析环境变量（支持逗号分隔的列表）
    _env_hosts_list = [h.strip() for h in _env_allowed_hosts.split(",") if h.strip()]
    # 将环境变量中的主机添加到默认列表
    # 如果主机没有端口，自动添加 ":*" 通配符
    for host in _env_hosts_list:
        # 如果主机不包含端口，添加 ":*" 通配符
        if ":" not in host:
            host_with_port = f"{host}:*"
        else:
            host_with_port = host
        
        # 添加到 allowed_hosts（如果尚未存在）
        if host_with_port not in _default_allowed_hosts:
            _default_allowed_hosts.append(host_with_port)
        
        # 同时添加到 allowed_origins（添加 https:// 前缀）
        origin = f"https://{host_with_port}"
        if origin not in _default_allowed_origins:
            _default_allowed_origins.append(origin)

# Creates the singleton.
mcp = FastMCP(
    "Google Analytics Server",
    # Allow configuring the HTTP server when using sse / streamable-http transports.
    host=os.getenv("ANALYTICS_MCP_HOST", "127.0.0.1"),
    port=int(os.getenv("ANALYTICS_MCP_PORT", "8000")),
    mount_path=os.getenv("ANALYTICS_MCP_MOUNT_PATH", "/"),
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False,
        allowed_hosts=_default_allowed_hosts,
        allowed_origins=_default_allowed_origins,
    ),
)

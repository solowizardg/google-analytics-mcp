#!/usr/bin/env python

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

"""Entry point for the Google Analytics MCP server."""

from __future__ import annotations

import argparse
import logging
import os
from typing import Sequence

from analytics_mcp.config import apply_default_env

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# Apply local-debug defaults (ADC path / project id) before importing tools.
apply_default_env()

from analytics_mcp.coordinator import mcp

# The following imports are necessary to register the tools with the `mcp`
# object, even though they are not directly used in this file.
# The `# noqa: F401` comment tells the linter to ignore the "unused import"
# warning.
from analytics_mcp.tools.admin import info  # noqa: F401
from analytics_mcp.tools.reporting import realtime  # noqa: F401
from analytics_mcp.tools.reporting import core  # noqa: F401


def _apply_runtime_overrides(args: argparse.Namespace) -> None:
    """Applies runtime overrides to the singleton `mcp` settings.

    We keep `mcp` as a singleton so tool registration continues to work, but
    allow overriding a few server settings at runtime (primarily for HTTP
    transports).
    """
    if getattr(args, "host", None):
        mcp.settings.host = args.host
    if getattr(args, "port", None) is not None:
        mcp.settings.port = args.port
    if getattr(args, "mount_path", None):
        mcp.settings.mount_path = args.mount_path


def run_server(argv: Sequence[str] | None = None) -> None:
    """Runs the server.

    Serves as the entrypoint for the 'runmcp' command.
    """
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse", "streamable-http"],
        default=os.getenv("ANALYTICS_MCP_TRANSPORT", "stdio"),
        help=(
            "传输方式：stdio(默认)/sse(HTTP)/streamable-http(HTTP)。也可用环境变量 "
            "ANALYTICS_MCP_TRANSPORT 设置。"
        ),
    )
    parser.add_argument(
        "--host",
        default=os.getenv("ANALYTICS_MCP_HOST"),
        help="HTTP 模式绑定地址（仅对 sse/streamable-http 有意义）。",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=(int(os.getenv("ANALYTICS_MCP_PORT")) if os.getenv("ANALYTICS_MCP_PORT") else None),
        help="HTTP 模式端口（仅对 sse/streamable-http 有意义）。",
    )
    parser.add_argument(
        "--mount-path",
        dest="mount_path",
        default=os.getenv("ANALYTICS_MCP_MOUNT_PATH"),
        help="HTTP 路由挂载前缀（例如 /analytics）。",
    )

    # 保持向后兼容：允许上游传入未知参数时不直接报错。
    args, _unknown = parser.parse_known_args(argv)

    _apply_runtime_overrides(args)
    mcp.run(transport=args.transport, mount_path=args.mount_path)


if __name__ == "__main__":
    run_server()

"""Configuration helpers for local development.

This module intentionally keeps dependencies minimal and only deals with
environment-variable defaults.
"""

from __future__ import annotations

import os
from pathlib import Path


def _repo_root() -> Path:
    # analytics_mcp/ is a top-level package directory in this repo.
    return Path(__file__).resolve().parents[1]


def apply_default_env() -> None:
    """Apply default environment variables for local debugging.

    Behavior:
    - If GOOGLE_APPLICATION_CREDENTIALS is not set, try to point it at
      <repo_root>/application_default_credentials.json (if present).
    - If GOOGLE_PROJECT_ID is not set, allow setting it via
      ANALYTICS_MCP_DEFAULT_PROJECT_ID.
    """

    # 1) Default ADC path for local debugging
    if not os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
        default_adc = os.getenv("ANALYTICS_MCP_DEFAULT_CREDENTIALS")
        if default_adc:
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = default_adc
        else:
            candidate = _repo_root() / "application_default_credentials.json"
            if candidate.exists():
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(candidate)

    # 2) Optional default project id (not required by this server, but convenient)
    # google-auth prefers GOOGLE_CLOUD_PROJECT / GCLOUD_PROJECT; some tooling uses GOOGLE_PROJECT_ID.
    effective_project_id = (
        os.getenv("ANALYTICS_MCP_DEFAULT_PROJECT_ID")
        or os.getenv("GOOGLE_CLOUD_PROJECT")
        or os.getenv("GCLOUD_PROJECT")
        or os.getenv("GOOGLE_PROJECT_ID")
    )
    if effective_project_id:
        if not os.getenv("GOOGLE_PROJECT_ID"):
            os.environ["GOOGLE_PROJECT_ID"] = effective_project_id
        if not os.getenv("GOOGLE_CLOUD_PROJECT"):
            os.environ["GOOGLE_CLOUD_PROJECT"] = effective_project_id
        if not os.getenv("GCLOUD_PROJECT"):
            os.environ["GCLOUD_PROJECT"] = effective_project_id



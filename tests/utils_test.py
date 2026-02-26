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

"""Test cases for the utils module."""

from unittest import mock
import unittest

import google.api_core.exceptions

from analytics_mcp.exceptions import UnauthorizedError
from analytics_mcp.tools import utils


class TestUtils(unittest.TestCase):
    """Test cases for the utils module."""

    def test_construct_property_rn(self):
        """Tests construct_property_rn using valid input."""
        self.assertEqual(
            utils.construct_property_rn(12345),
            "properties/12345",
            "Numeric property ID should b considered valid",
        )
        self.assertEqual(
            utils.construct_property_rn("12345"),
            "properties/12345",
            "Numeric property ID as string should be considered valid",
        )
        self.assertEqual(
            utils.construct_property_rn(" 12345  "),
            "properties/12345",
            "Whitespace around property ID should be considered valid",
        )
        self.assertEqual(
            utils.construct_property_rn("properties/12345"),
            "properties/12345",
            "Full resource name should be considered valid",
        )

    def test_construct_property_rn_invalid_input(self):
        """Tests that construct_property_rn raises a ValueError for invalid input."""
        with self.assertRaises(ValueError, msg="None should fail"):
            utils.construct_property_rn(None)
        with self.assertRaises(ValueError, msg="Empty string should fail"):
            utils.construct_property_rn("")
        with self.assertRaises(
            ValueError, msg="Non-numeric string should fail"
        ):
            utils.construct_property_rn("abc")
        with self.assertRaises(
            ValueError, msg="Resource name without ID should fail"
        ):
            utils.construct_property_rn("properties/")
        with self.assertRaises(
            ValueError, msg="Resource name with non-numeric ID should fail"
        ):
            utils.construct_property_rn("properties/abc")
        with self.assertRaises(
            ValueError,
            msg="Resource name with more than 2 components should fail",
        ):
            utils.construct_property_rn("properties/123/abc")


class TestExecuteApiWithTokenRetry(unittest.IsolatedAsyncioTestCase):
    """Test cases for execute_api_with_token_retry."""

    async def test_retries_once_after_unauthenticated(self):
        calls = {"count": 0}

        async def api_call():
            calls["count"] += 1
            if calls["count"] == 1:
                raise google.api_core.exceptions.Unauthenticated(
                    "Request had invalid authentication credentials"
                )
            return "ok"

        with mock.patch(
            "analytics_mcp.tools.utils.refresh_ga_token",
            return_value={"token": "new-token"},
        ) as mock_refresh:
            result = await utils.execute_api_with_token_retry(
                api_call, site_id="s1", tenant_id="t1"
            )

        self.assertEqual(result, "ok")
        self.assertEqual(calls["count"], 2)
        mock_refresh.assert_called_once_with("s1", "t1")

    async def test_raises_unauthorized_when_refresh_fails(self):
        async def api_call():
            raise google.api_core.exceptions.Unauthenticated(
                "Request had invalid authentication credentials"
            )

        with mock.patch(
            "analytics_mcp.tools.utils.refresh_ga_token",
            side_effect=RuntimeError("platform token missing"),
        ):
            with self.assertRaises(UnauthorizedError) as ctx:
                await utils.execute_api_with_token_retry(
                    api_call, site_id="s1", tenant_id="t1"
                )

        self.assertIn("OAuth Unauthorized", str(ctx.exception))

    async def test_raises_unauthorized_when_retry_still_auth_error(self):
        async def api_call():
            raise google.api_core.exceptions.Unauthenticated(
                "Request had invalid authentication credentials"
            )

        with mock.patch(
            "analytics_mcp.tools.utils.refresh_ga_token",
            return_value={"token": "new-token"},
        ):
            with self.assertRaises(UnauthorizedError) as ctx:
                await utils.execute_api_with_token_retry(
                    api_call, site_id="s1", tenant_id="t1"
                )

        self.assertIn("OAuth Unauthorized", str(ctx.exception))

    async def test_retries_once_after_service_unavailable_invalid_grant(self):
        """503 Getting metadata from plugin failed + invalid_grant 应触发刷新并重试。"""
        calls = {"count": 0}

        async def api_call():
            calls["count"] += 1
            if calls["count"] == 1:
                raise google.api_core.exceptions.ServiceUnavailable(
                    "503 Getting metadata from plugin failed with error: "
                    "('invalid_grant: Token has been expired or revoked.', "
                    "{'error': 'invalid_grant', 'error_description': 'Token has been expired or revoked.'})"
                )
            return "ok"

        with mock.patch(
            "analytics_mcp.tools.utils.refresh_ga_token",
            return_value={"token": "new-token"},
        ) as mock_refresh:
            result = await utils.execute_api_with_token_retry(
                api_call, site_id="s1", tenant_id="t1"
            )

        self.assertEqual(result, "ok")
        self.assertEqual(calls["count"], 2)
        mock_refresh.assert_called_once_with("s1", "t1")

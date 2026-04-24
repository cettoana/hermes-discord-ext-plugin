"""Shared test helpers: fake urllib responses + env setup mixin."""

import io
import json
import os
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import tools  # noqa: E402


def fake_response(body, status=200):
    raw = json.dumps(body).encode("utf-8") if body is not None else b""
    resp = mock.MagicMock()
    resp.read.return_value = raw
    resp.getcode.return_value = status
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    return resp


def fake_http_error(status, body):
    raw = json.dumps(body).encode("utf-8")
    return urllib.error.HTTPError(
        url="https://discord.com/api/v10/x",
        code=status,
        msg="err",
        hdrs=None,  # type: ignore[arg-type]
        fp=io.BytesIO(raw),
    )


class TokenEnvMixin(unittest.TestCase):
    """Installs DISCORD_BOT_TOKEN and clears unrelated env vars for each test."""

    def setUp(self):
        self._env = mock.patch.dict(
            os.environ,
            {tools.DISCORD_BOT_TOKEN_ENV: "tok"},
            clear=True,
        )
        self._env.start()
        # Clear the bot-ID cache so tests that rely on GET /users/@me firing
        # aren't affected by leftover cache state from a previous test.
        tools._client._BOT_ID_CACHE.clear()

    def tearDown(self):
        self._env.stop()

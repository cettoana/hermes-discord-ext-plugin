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


def _fake_response(body, status=200):
    raw = json.dumps(body).encode("utf-8") if body is not None else b""
    resp = mock.MagicMock()
    resp.read.return_value = raw
    resp.getcode.return_value = status
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    return resp


def _fake_http_error(status, body):
    raw = json.dumps(body).encode("utf-8")
    return urllib.error.HTTPError(
        url="https://discord.com/api/v10/x",
        code=status,
        msg="err",
        hdrs=None,  # type: ignore[arg-type]
        fp=io.BytesIO(raw),
    )


class _TokenEnvMixin:
    """Installs DISCORD_BOT_TOKEN in the environment and clears the delete flag."""

    def setUp(self):
        self._env = mock.patch.dict(
            os.environ,
            {tools.DISCORD_BOT_TOKEN_ENV: "tok"},
            clear=True,
        )
        self._env.start()

    def tearDown(self):
        self._env.stop()


class EditMessageTests(_TokenEnvMixin, unittest.TestCase):
    def test_requires_content_or_embeds(self):
        result = json.loads(tools.edit_message({"channel_id": "c", "message_id": "m"}))
        self.assertIn("error", result)
        self.assertIn("at least one of", result["error"])

    def test_content_too_long(self):
        result = json.loads(
            tools.edit_message(
                {"channel_id": "c", "message_id": "m", "content": "x" * 2001}
            )
        )
        self.assertIn("error", result)
        self.assertEqual(result["length"], 2001)

    def test_embed_validation_reuses_size_limits(self):
        result = json.loads(
            tools.edit_message(
                {
                    "channel_id": "c",
                    "message_id": "m",
                    "embeds": [{"title": "x" * 257}],
                }
            )
        )
        self.assertIn("error", result)
        self.assertIn("title", result["error"])

    def test_success_content_only(self):
        fake = _fake_response({"id": "m", "channel_id": "c"})
        with mock.patch(
            "tools._client.urllib.request.urlopen", return_value=fake
        ) as urlopen:
            result = json.loads(
                tools.edit_message(
                    {"channel_id": "c", "message_id": "m", "content": "updated"}
                )
            )
        self.assertTrue(result["success"])
        self.assertEqual(result["message_id"], "m")

        req = urlopen.call_args.args[0]
        self.assertEqual(req.method, "PATCH")
        self.assertTrue(req.full_url.endswith("/channels/c/messages/m"))
        body = json.loads(req.data.decode("utf-8"))
        self.assertEqual(body, {"content": "updated"})

    def test_api_error_passthrough(self):
        err = _fake_http_error(403, {"message": "Cannot edit this message"})
        with mock.patch("tools._client.urllib.request.urlopen", side_effect=err):
            result = json.loads(
                tools.edit_message(
                    {"channel_id": "c", "message_id": "m", "content": "x"}
                )
            )
        self.assertIn("error", result)
        self.assertEqual(result["status"], 403)


class DeleteMessageTests(_TokenEnvMixin, unittest.TestCase):
    def test_refuses_other_author_without_flag(self):
        # Sequence: GET /users/@me, GET /channels/c/messages/m
        me = _fake_response({"id": "BOT_ID"})
        target = _fake_response({"id": "m", "author": {"id": "OTHER_USER"}})
        with mock.patch(
            "tools._client.urllib.request.urlopen", side_effect=[me, target]
        ) as urlopen:
            result = json.loads(
                tools.delete_message({"channel_id": "c", "message_id": "m"})
            )
        self.assertIn("error", result)
        self.assertIn("Refusing to delete", result["error"])
        self.assertEqual(result["author_id"], "OTHER_USER")
        self.assertEqual(result["bot_id"], "BOT_ID")
        # No DELETE call issued — only the two GETs
        self.assertEqual(urlopen.call_count, 2)

    def test_deletes_own_message_without_flag(self):
        me = _fake_response({"id": "BOT_ID"})
        target = _fake_response({"id": "m", "author": {"id": "BOT_ID"}})
        delete = _fake_response(None, status=204)
        with mock.patch(
            "tools._client.urllib.request.urlopen",
            side_effect=[me, target, delete],
        ) as urlopen:
            result = json.loads(
                tools.delete_message({"channel_id": "c", "message_id": "m"})
            )
        self.assertTrue(result["success"])
        self.assertEqual(result["message_id"], "m")
        self.assertEqual(urlopen.call_count, 3)
        delete_req = urlopen.call_args_list[2].args[0]
        self.assertEqual(delete_req.method, "DELETE")

    def test_flag_skips_self_check(self):
        delete = _fake_response(None, status=204)
        with (
            mock.patch.dict(
                os.environ,
                {
                    tools.DISCORD_BOT_TOKEN_ENV: "tok",
                    tools.ALLOW_DELETE_OTHERS_ENV: "true",
                },
                clear=True,
            ),
            mock.patch(
                "tools._client.urllib.request.urlopen", return_value=delete
            ) as urlopen,
        ):
            result = json.loads(
                tools.delete_message({"channel_id": "c", "message_id": "m"})
            )
        self.assertTrue(result["success"])
        self.assertEqual(urlopen.call_count, 1)  # skipped GETs
        self.assertEqual(urlopen.call_args.args[0].method, "DELETE")

    def test_missing_required(self):
        for missing in ("channel_id", "message_id"):
            args = {"channel_id": "c", "message_id": "m"}
            args.pop(missing)
            result = json.loads(tools.delete_message(args))
            self.assertIn("error", result, f"missing={missing}")


class AddReactionTests(_TokenEnvMixin, unittest.TestCase):
    def test_rejects_slash_in_emoji(self):
        result = json.loads(
            tools.add_reaction(
                {"channel_id": "c", "message_id": "m", "emoji": "../evil"}
            )
        )
        self.assertIn("error", result)

    def test_rejects_bad_custom_format(self):
        result = json.loads(
            tools.add_reaction(
                {"channel_id": "c", "message_id": "m", "emoji": "foo:notanid"}
            )
        )
        self.assertIn("error", result)
        self.assertIn("custom format", result["error"])

    def test_unicode_emoji_url_encoded(self):
        fake = _fake_response(None, status=204)
        with mock.patch(
            "tools._client.urllib.request.urlopen", return_value=fake
        ) as urlopen:
            result = json.loads(
                tools.add_reaction(
                    {"channel_id": "c", "message_id": "m", "emoji": "👍"}
                )
            )
        self.assertTrue(result["success"])
        self.assertEqual(result["emoji"], "👍")

        req = urlopen.call_args.args[0]
        self.assertEqual(req.method, "PUT")
        # URL must have percent-encoded emoji, not raw bytes
        self.assertIn("%F0%9F%91%8D", req.full_url)
        self.assertTrue(req.full_url.endswith("/@me"))

    def test_custom_emoji_preserves_colon(self):
        fake = _fake_response(None, status=204)
        with mock.patch(
            "tools._client.urllib.request.urlopen", return_value=fake
        ) as urlopen:
            tools.add_reaction(
                {
                    "channel_id": "c",
                    "message_id": "m",
                    "emoji": "partyparrot:123456789012345678",
                }
            )
        # The colon must be preserved (Discord's custom-emoji format)
        self.assertIn(
            "partyparrot:123456789012345678", urlopen.call_args.args[0].full_url
        )

    def test_api_error_passthrough(self):
        err = _fake_http_error(404, {"message": "Unknown Message", "code": 10008})
        with mock.patch("tools._client.urllib.request.urlopen", side_effect=err):
            result = json.loads(
                tools.add_reaction(
                    {"channel_id": "c", "message_id": "m", "emoji": "👍"}
                )
            )
        self.assertIn("error", result)
        self.assertEqual(result["status"], 404)
        self.assertEqual(result["body"]["code"], 10008)


class RemoveReactionTests(_TokenEnvMixin, unittest.TestCase):
    def test_success_uses_delete_method(self):
        fake = _fake_response(None, status=204)
        with mock.patch(
            "tools._client.urllib.request.urlopen", return_value=fake
        ) as urlopen:
            result = json.loads(
                tools.remove_reaction(
                    {"channel_id": "c", "message_id": "m", "emoji": "👍"}
                )
            )
        self.assertTrue(result["success"])
        self.assertEqual(urlopen.call_args.args[0].method, "DELETE")

    def test_missing_emoji(self):
        result = json.loads(
            tools.remove_reaction({"channel_id": "c", "message_id": "m"})
        )
        self.assertIn("error", result)
        self.assertIn("emoji", result["error"])


if __name__ == "__main__":
    unittest.main()

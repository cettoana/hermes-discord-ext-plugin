import json
import os
import unittest
from unittest import mock

import tools  # noqa: E402
from tests._fakes import TokenEnvMixin, fake_http_error, fake_response


class EditMessageTests(TokenEnvMixin):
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
        fake = fake_response({"id": "m", "channel_id": "c"})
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
        err = fake_http_error(403, {"message": "Cannot edit this message"})
        with mock.patch("tools._client.urllib.request.urlopen", side_effect=err):
            result = json.loads(
                tools.edit_message(
                    {"channel_id": "c", "message_id": "m", "content": "x"}
                )
            )
        self.assertIn("error", result)
        self.assertEqual(result["status"], 403)


class DeleteMessageTests(TokenEnvMixin):
    def test_refuses_other_author_without_flag(self):
        # Sequence: GET /users/@me, GET /channels/c/messages/m
        me = fake_response({"id": "BOT_ID"})
        target = fake_response({"id": "m", "author": {"id": "OTHER_USER"}})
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
        self.assertEqual(urlopen.call_count, 2)

    def test_deletes_own_message_without_flag(self):
        me = fake_response({"id": "BOT_ID"})
        target = fake_response({"id": "m", "author": {"id": "BOT_ID"}})
        delete = fake_response(None, status=204)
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
        delete = fake_response(None, status=204)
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


class AddReactionTests(TokenEnvMixin):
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
        fake = fake_response(None, status=204)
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
        fake = fake_response(None, status=204)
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
        err = fake_http_error(404, {"message": "Unknown Message", "code": 10008})
        with mock.patch("tools._client.urllib.request.urlopen", side_effect=err):
            result = json.loads(
                tools.add_reaction(
                    {"channel_id": "c", "message_id": "m", "emoji": "👍"}
                )
            )
        self.assertIn("error", result)
        self.assertEqual(result["status"], 404)
        self.assertEqual(result["body"]["code"], 10008)


class RemoveReactionTests(TokenEnvMixin):
    def test_success_uses_delete_method(self):
        fake = fake_response(None, status=204)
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

    def test_api_error_passthrough(self):
        err = fake_http_error(404, {"message": "Unknown Reaction", "code": 10014})
        with mock.patch("tools._client.urllib.request.urlopen", side_effect=err):
            result = json.loads(
                tools.remove_reaction(
                    {"channel_id": "c", "message_id": "m", "emoji": "👍"}
                )
            )
        self.assertIn("error", result)
        self.assertEqual(result["status"], 404)
        self.assertEqual(result["body"]["code"], 10014)


class BotIdCacheTests(TokenEnvMixin):
    """A second delete on the same token must not re-GET /users/@me."""

    def test_second_delete_skips_bot_identity_lookup(self):
        me = fake_response({"id": "BOT_ID"})
        target1 = fake_response({"id": "m1", "author": {"id": "BOT_ID"}})
        delete1 = fake_response(None, status=204)
        target2 = fake_response({"id": "m2", "author": {"id": "BOT_ID"}})
        delete2 = fake_response(None, status=204)
        with mock.patch(
            "tools._client.urllib.request.urlopen",
            side_effect=[me, target1, delete1, target2, delete2],
        ) as urlopen:
            r1 = json.loads(
                tools.delete_message({"channel_id": "c", "message_id": "m1"})
            )
            r2 = json.loads(
                tools.delete_message({"channel_id": "c", "message_id": "m2"})
            )
        self.assertTrue(r1["success"])
        self.assertTrue(r2["success"])
        # First delete: GET @me + GET target + DELETE = 3 calls.
        # Second delete: GET target + DELETE = 2 calls (bot ID cached).
        self.assertEqual(urlopen.call_count, 5)


if __name__ == "__main__":
    unittest.main()

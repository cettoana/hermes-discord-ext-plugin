import json
import os
import unittest
from unittest import mock

import tools  # noqa: E402
from tests._fakes import TokenEnvMixin, fake_http_error, fake_response


class TokenMissingTests(unittest.TestCase):
    def setUp(self):
        self._env = mock.patch.dict(os.environ, {}, clear=True)
        self._env.start()

    def tearDown(self):
        self._env.stop()

    def test_create_forum_post_missing_token(self):
        result = json.loads(
            tools.create_forum_post({"channel_id": "1", "title": "t", "content": "c"})
        )
        self.assertIn("error", result)
        self.assertIn(tools.DISCORD_BOT_TOKEN_ENV, result["error"])

    def test_send_embed_message_missing_token(self):
        result = json.loads(
            tools.send_embed_message({"channel_id": "1", "embeds": [{"title": "t"}]})
        )
        self.assertIn("error", result)
        self.assertIn(tools.DISCORD_BOT_TOKEN_ENV, result["error"])


class CreateForumPostTests(TokenEnvMixin):
    def test_success(self):
        fake = fake_response(
            {
                "id": "thread123",
                "name": "hello",
                "parent_id": "channel456",
            }
        )
        with mock.patch(
            "tools._client.urllib.request.urlopen", return_value=fake
        ) as urlopen:
            result = json.loads(
                tools.create_forum_post(
                    {
                        "channel_id": "channel456",
                        "title": "hello",
                        "content": "world",
                        "auto_archive_duration": 4320,
                    }
                )
            )

        self.assertTrue(result["success"])
        self.assertEqual(result["thread_id"], "thread123")
        self.assertEqual(result["thread_name"], "hello")
        self.assertEqual(result["parent_id"], "channel456")

        req = urlopen.call_args.args[0]
        self.assertEqual(req.method, "POST")
        self.assertTrue(req.full_url.endswith("/channels/channel456/threads"))
        body = json.loads(req.data.decode("utf-8"))
        self.assertEqual(body["name"], "hello")
        self.assertEqual(body["auto_archive_duration"], 4320)
        self.assertEqual(body["message"]["content"], "world")
        self.assertEqual(req.headers["Authorization"], "Bot tok")

    def test_api_400(self):
        err = fake_http_error(400, {"message": "Invalid Form Body", "code": 50035})
        with mock.patch("tools._client.urllib.request.urlopen", side_effect=err):
            result = json.loads(
                tools.create_forum_post(
                    {
                        "channel_id": "channel456",
                        "title": "hello",
                        "content": "world",
                    }
                )
            )
        self.assertIn("error", result)
        self.assertEqual(result["status"], 400)
        self.assertEqual(result["body"]["code"], 50035)

    def test_invalid_auto_archive(self):
        result = json.loads(
            tools.create_forum_post(
                {
                    "channel_id": "channel456",
                    "title": "hello",
                    "content": "world",
                    "auto_archive_duration": 999,
                }
            )
        )
        self.assertIn("error", result)
        self.assertEqual(result["got"], 999)

    def test_missing_required(self):
        for missing in ("channel_id", "title", "content"):
            args = {"channel_id": "c", "title": "t", "content": "c"}
            args.pop(missing)
            result = json.loads(tools.create_forum_post(args))
            self.assertIn("error", result, f"missing={missing}")


class SendEmbedMessageTests(TokenEnvMixin):
    def test_empty_embeds_rejected(self):
        result = json.loads(tools.send_embed_message({"channel_id": "c", "embeds": []}))
        self.assertIn("error", result)
        self.assertIn("non-empty", result["error"])

    def test_title_too_long(self):
        result = json.loads(
            tools.send_embed_message(
                {
                    "channel_id": "c",
                    "embeds": [{"title": "x" * 257}],
                }
            )
        )
        self.assertIn("error", result)
        self.assertIn("title", result["error"])

    def test_description_too_long(self):
        result = json.loads(
            tools.send_embed_message(
                {
                    "channel_id": "c",
                    "embeds": [{"description": "x" * 4097}],
                }
            )
        )
        self.assertIn("error", result)
        self.assertIn("description", result["error"])

    def test_embed_must_be_object(self):
        result = json.loads(
            tools.send_embed_message(
                {
                    "channel_id": "c",
                    "embeds": ["not an object"],
                }
            )
        )
        self.assertIn("error", result)

    def test_success_with_reply(self):
        fake = fake_response({"id": "msg789", "channel_id": "c"})
        with mock.patch(
            "tools._client.urllib.request.urlopen", return_value=fake
        ) as urlopen:
            result = json.loads(
                tools.send_embed_message(
                    {
                        "channel_id": "c",
                        "embeds": [{"title": "ok", "description": "done"}],
                        "content": "hi",
                        "reply_to_message_id": "m1",
                    }
                )
            )

        self.assertTrue(result["success"])
        self.assertEqual(result["message_id"], "msg789")
        self.assertEqual(result["channel_id"], "c")

        req = urlopen.call_args.args[0]
        self.assertEqual(req.method, "POST")
        self.assertTrue(req.full_url.endswith("/channels/c/messages"))
        body = json.loads(req.data.decode("utf-8"))
        self.assertEqual(body["content"], "hi")
        self.assertEqual(body["embeds"][0]["title"], "ok")
        self.assertEqual(
            body["message_reference"],
            {
                "message_id": "m1",
                "channel_id": "c",
            },
        )


if __name__ == "__main__":
    unittest.main()

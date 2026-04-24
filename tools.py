import functools
import json
import os
import urllib.error
import urllib.request

DISCORD_API_BASE = "https://discord.com/api/v10"
DISCORD_BOT_TOKEN_ENV = "DISCORD_BOT_TOKEN"
ALLOWED_AUTO_ARCHIVE = (60, 1440, 4320, 10080)
EMBED_TITLE_MAX = 256
EMBED_DESCRIPTION_MAX = 4096


def _err(msg, **extra):
    payload = {"error": msg}
    payload.update(extra)
    return json.dumps(payload)


def _get_token():
    token = os.environ.get(DISCORD_BOT_TOKEN_ENV)
    if not token:
        return None, _err(f"{DISCORD_BOT_TOKEN_ENV} environment variable is not set")
    return token, None


def _require_str(args, key):
    v = args.get(key)
    if not v or not isinstance(v, str):
        return None, _err(f"`{key}` is required and must be a string")
    return v, None


def _safe_handler(fn):
    @functools.wraps(fn)
    def wrapper(args: dict, **kwargs) -> str:
        try:
            return fn(args, **kwargs)
        except Exception as e:
            return _err(f"Unexpected error in {fn.__name__}: {type(e).__name__}: {e}")

    return wrapper


def _safe_json(raw):
    if not raw:
        return None
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return raw


def _request(method, path, token, body=None):
    """Perform a Discord REST call.

    Returns (parsed_json_or_text, error_json_str_or_None).
    """
    url = f"{DISCORD_API_BASE}{path}"
    data = None
    headers = {
        "Authorization": f"Bot {token}",
        "User-Agent": "hermes-discord-ext-plugin/0.1.0 (+https://hermes-agent.nousresearch.com)",
    }
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url=url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace") if e.fp else ""
        return None, _err(
            f"Discord API error {e.code}",
            status=e.code,
            body=_safe_json(raw),
        )
    except urllib.error.URLError as e:
        return None, _err(f"Network error contacting Discord: {e.reason}")
    except Exception as e:
        return None, _err(f"Unexpected error: {type(e).__name__}: {e}")

    return _safe_json(raw), None


@_safe_handler
def create_forum_post(args: dict, **kwargs) -> str:
    channel_id, err = _require_str(args, "channel_id")
    if err:
        return err
    title, err = _require_str(args, "title")
    if err:
        return err
    content, err = _require_str(args, "content")
    if err:
        return err
    auto_archive_duration = args.get("auto_archive_duration", 1440)
    if auto_archive_duration not in ALLOWED_AUTO_ARCHIVE:
        return _err(
            "`auto_archive_duration` must be one of 60, 1440, 4320, 10080",
            got=auto_archive_duration,
        )

    token, token_err = _get_token()
    if token_err:
        return token_err

    body = {
        "name": title,
        "auto_archive_duration": auto_archive_duration,
        "message": {"content": content},
    }
    parsed, err = _request("POST", f"/channels/{channel_id}/threads", token, body)
    if err:
        return err

    thread = parsed if isinstance(parsed, dict) else {}
    return json.dumps(
        {
            "success": True,
            "thread_id": thread.get("id"),
            "thread_name": thread.get("name"),
            "parent_id": thread.get("parent_id", channel_id),
        }
    )


@_safe_handler
def send_embed_message(args: dict, **kwargs) -> str:
    channel_id, err = _require_str(args, "channel_id")
    if err:
        return err
    embeds = args.get("embeds")
    content = args.get("content")
    reply_to_message_id = args.get("reply_to_message_id")

    if not isinstance(embeds, list) or len(embeds) == 0:
        return _err("`embeds` must be a non-empty array of embed objects")
    if content is not None and not isinstance(content, str):
        return _err("`content` must be a string if provided")
    if reply_to_message_id is not None and not isinstance(reply_to_message_id, str):
        return _err("`reply_to_message_id` must be a string if provided")

    token, token_err = _get_token()
    if token_err:
        return token_err

    for i, embed in enumerate(embeds):
        if not isinstance(embed, dict):
            return _err(f"embeds[{i}] must be an object")
        title = embed.get("title")
        if title is not None and (
            not isinstance(title, str) or len(title) > EMBED_TITLE_MAX
        ):
            return _err(
                f"embeds[{i}].title must be a string <= {EMBED_TITLE_MAX} chars"
            )
        description = embed.get("description")
        if description is not None and (
            not isinstance(description, str) or len(description) > EMBED_DESCRIPTION_MAX
        ):
            return _err(
                f"embeds[{i}].description must be a string "
                f"<= {EMBED_DESCRIPTION_MAX} chars"
            )

    body: dict = {"embeds": embeds}
    if content:
        body["content"] = content
    if reply_to_message_id:
        body["message_reference"] = {
            "message_id": reply_to_message_id,
            "channel_id": channel_id,
        }

    parsed, err = _request("POST", f"/channels/{channel_id}/messages", token, body)
    if err:
        return err

    msg = parsed if isinstance(parsed, dict) else {}
    return json.dumps(
        {
            "success": True,
            "message_id": msg.get("id"),
            "channel_id": msg.get("channel_id", channel_id),
        }
    )

import functools
import json
import os
import re
import urllib.error
import urllib.request

DISCORD_API_BASE = "https://discord.com/api/v10"
DISCORD_BOT_TOKEN_ENV = "DISCORD_BOT_TOKEN"
ALLOW_DELETE_OTHERS_ENV = "DISCORD_EXT_ALLOW_DELETE_OTHERS"

ALLOWED_AUTO_ARCHIVE = (60, 1440, 4320, 10080)
EMBED_TITLE_MAX = 256
EMBED_DESCRIPTION_MAX = 4096
MESSAGE_CONTENT_MAX = 2000

_CUSTOM_EMOJI_RE = re.compile(r"^[a-zA-Z0-9_]{2,32}:\d{15,20}$")

# Bot identity is immutable per token, but the token can rotate. Keying the
# cache on the token string means rotation produces a different key and
# stale entries are never reused against a new token.
_BOT_ID_CACHE: dict[str, str] = {}


def _err(msg, **extra):
    payload = {"error": msg}
    payload.update(extra)
    return json.dumps(payload)


def _get_token():
    token = os.environ.get(DISCORD_BOT_TOKEN_ENV)
    if not token:
        return None, _err(f"{DISCORD_BOT_TOKEN_ENV} environment variable is not set")
    return token, None


def _resolve_bot_id(token):
    """Return the bot's user ID, caching per-token to avoid repeat GET /users/@me."""
    cached = _BOT_ID_CACHE.get(token)
    if cached:
        return cached, None
    me, err = _request("GET", "/users/@me", token)
    if err:
        return None, err
    bot_id = me.get("id") if isinstance(me, dict) else None
    if not bot_id:
        return None, _err("Could not resolve bot identity from /users/@me")
    _BOT_ID_CACHE[token] = bot_id
    return bot_id, None


def _require_str(args, key):
    v = args.get(key)
    if not v or not isinstance(v, str):
        return None, _err(f"`{key}` is required and must be a string")
    return v, None


def _require_emoji(args, key="emoji"):
    """Validate a Discord reaction emoji — unicode char(s) or custom `name:id`.

    Discord routes reactions via URL path; rejecting path separators and
    obviously-invalid shapes keeps us off unusual endpoint paths even if
    Discord's own router would already 400 them.
    """
    v = args.get(key)
    if not v or not isinstance(v, str):
        return None, _err(f"`{key}` is required and must be a string")
    if "/" in v or "?" in v or "#" in v:
        return None, _err(f"`{key}` must not contain URL separators")
    if ":" in v:
        if not _CUSTOM_EMOJI_RE.match(v):
            return None, _err(
                "`emoji` custom format must be `name:id` where id is a snowflake"
            )
    elif len(v) > 8:
        return None, _err("`emoji` must be a single unicode emoji or `name:id`")
    return v, None


def _validate_embeds(embeds):
    """Validate an embeds array the same way send_embed_message does.

    Returns (None, err_json) on failure, (normalized_embeds, None) on success.
    """
    if not isinstance(embeds, list) or len(embeds) == 0:
        return None, _err("`embeds` must be a non-empty array of embed objects")
    for i, embed in enumerate(embeds):
        if not isinstance(embed, dict):
            return None, _err(f"embeds[{i}] must be an object")
        title = embed.get("title")
        if title is not None and (
            not isinstance(title, str) or len(title) > EMBED_TITLE_MAX
        ):
            return None, _err(
                f"embeds[{i}].title must be a string <= {EMBED_TITLE_MAX} chars"
            )
        description = embed.get("description")
        if description is not None and (
            not isinstance(description, str) or len(description) > EMBED_DESCRIPTION_MAX
        ):
            return None, _err(
                f"embeds[{i}].description must be a string "
                f"<= {EMBED_DESCRIPTION_MAX} chars"
            )
    return embeds, None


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
        "User-Agent": "hermes-discord-ext-plugin/0.2.0 (+https://hermes-agent.nousresearch.com)",
    }
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url=url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            status = resp.getcode()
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

    # Discord returns 204 No Content on some endpoints (e.g. DELETE message,
    # PUT reaction). Treat empty body on 2xx as a success sentinel.
    if status == 204 or not raw:
        return {}, None
    return _safe_json(raw), None

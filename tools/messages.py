import json
import os

from ._client import (
    ALLOW_DELETE_OTHERS_ENV,
    MESSAGE_CONTENT_MAX,
    _err,
    _get_token,
    _request,
    _require_str,
    _safe_handler,
    _validate_embeds,
)


@_safe_handler
def send_embed_message(args: dict, **kwargs) -> str:
    channel_id, err = _require_str(args, "channel_id")
    if err:
        return err
    embeds = args.get("embeds")
    content = args.get("content")
    reply_to_message_id = args.get("reply_to_message_id")

    if content is not None and not isinstance(content, str):
        return _err("`content` must be a string if provided")
    if reply_to_message_id is not None and not isinstance(reply_to_message_id, str):
        return _err("`reply_to_message_id` must be a string if provided")
    _, embed_err = _validate_embeds(embeds)
    if embed_err:
        return embed_err

    token, token_err = _get_token()
    if token_err:
        return token_err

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


@_safe_handler
def edit_message(args: dict, **kwargs) -> str:
    channel_id, err = _require_str(args, "channel_id")
    if err:
        return err
    message_id, err = _require_str(args, "message_id")
    if err:
        return err
    content = args.get("content")
    embeds = args.get("embeds")

    if content is None and embeds is None:
        return _err("`edit_message` requires at least one of `content` or `embeds`")
    if content is not None:
        if not isinstance(content, str):
            return _err("`content` must be a string if provided")
        if len(content) > MESSAGE_CONTENT_MAX:
            return _err(
                f"`content` must be <= {MESSAGE_CONTENT_MAX} chars",
                length=len(content),
            )
    if embeds is not None:
        _, embed_err = _validate_embeds(embeds)
        if embed_err:
            return embed_err

    token, token_err = _get_token()
    if token_err:
        return token_err

    body: dict = {}
    if content is not None:
        body["content"] = content
    if embeds is not None:
        body["embeds"] = embeds

    parsed, err = _request(
        "PATCH", f"/channels/{channel_id}/messages/{message_id}", token, body
    )
    if err:
        return err

    msg = parsed if isinstance(parsed, dict) else {}
    return json.dumps(
        {
            "success": True,
            "message_id": msg.get("id", message_id),
            "channel_id": msg.get("channel_id", channel_id),
        }
    )


def _allow_delete_others() -> bool:
    return os.environ.get(ALLOW_DELETE_OTHERS_ENV, "").strip().lower() == "true"


@_safe_handler
def delete_message(args: dict, **kwargs) -> str:
    channel_id, err = _require_str(args, "channel_id")
    if err:
        return err
    message_id, err = _require_str(args, "message_id")
    if err:
        return err

    token, token_err = _get_token()
    if token_err:
        return token_err

    # Self-gate: refuse to delete messages the bot didn't author, unless the
    # user has explicitly opted into moderation-style deletes. Two extra GETs
    # (bot identity + target message) are cheap insurance against an agent
    # being tricked into erasing other users' posts.
    if not _allow_delete_others():
        me, err = _request("GET", "/users/@me", token)
        if err:
            return err
        bot_id = me.get("id") if isinstance(me, dict) else None
        if not bot_id:
            return _err("Could not resolve bot identity from /users/@me")

        target, err = _request(
            "GET", f"/channels/{channel_id}/messages/{message_id}", token
        )
        if err:
            return err
        author_id = None
        if isinstance(target, dict):
            author = target.get("author")
            if isinstance(author, dict):
                author_id = author.get("id")
        if author_id != bot_id:
            return _err(
                "Refusing to delete a message not authored by this bot. "
                f"Set {ALLOW_DELETE_OTHERS_ENV}=true to allow moderation deletes.",
                author_id=author_id,
                bot_id=bot_id,
            )

    _, err = _request("DELETE", f"/channels/{channel_id}/messages/{message_id}", token)
    if err:
        return err

    return json.dumps(
        {"success": True, "channel_id": channel_id, "message_id": message_id}
    )

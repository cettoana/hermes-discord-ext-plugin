import json
import urllib.parse

from ._client import (
    _get_token,
    _request,
    _require_emoji,
    _require_str,
    _safe_handler,
)


def _encode_emoji(emoji):
    # Keep ':' unencoded so Discord parses custom-emoji `name:id` format.
    return urllib.parse.quote(emoji, safe=":")


def _reaction_path(channel_id, message_id, emoji):
    encoded = _encode_emoji(emoji)
    return f"/channels/{channel_id}/messages/{message_id}/reactions/{encoded}/@me"


@_safe_handler
def add_reaction(args: dict, **kwargs) -> str:
    channel_id, err = _require_str(args, "channel_id")
    if err:
        return err
    message_id, err = _require_str(args, "message_id")
    if err:
        return err
    emoji, err = _require_emoji(args)
    if err:
        return err

    token, token_err = _get_token()
    if token_err:
        return token_err

    _, err = _request("PUT", _reaction_path(channel_id, message_id, emoji), token)
    if err:
        return err

    return json.dumps(
        {
            "success": True,
            "channel_id": channel_id,
            "message_id": message_id,
            "emoji": emoji,
        }
    )


@_safe_handler
def remove_reaction(args: dict, **kwargs) -> str:
    channel_id, err = _require_str(args, "channel_id")
    if err:
        return err
    message_id, err = _require_str(args, "message_id")
    if err:
        return err
    emoji, err = _require_emoji(args)
    if err:
        return err

    token, token_err = _get_token()
    if token_err:
        return token_err

    _, err = _request("DELETE", _reaction_path(channel_id, message_id, emoji), token)
    if err:
        return err

    return json.dumps(
        {
            "success": True,
            "channel_id": channel_id,
            "message_id": message_id,
            "emoji": emoji,
        }
    )

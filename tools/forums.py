import json

from ._client import (
    ALLOWED_AUTO_ARCHIVE,
    _err,
    _get_token,
    _request,
    _require_str,
    _safe_handler,
)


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

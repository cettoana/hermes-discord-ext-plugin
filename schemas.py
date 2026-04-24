CREATE_FORUM_POST = {
    "name": "create_forum_post",
    "description": (
        "Create a new forum thread in a Discord forum channel with explicit "
        "control over the thread title and auto-archive duration. "
        "Prefer this over a generic send_message when the thread title must be "
        "set exactly (not derived from the message body) or when the post needs "
        "a non-default archive window — common for RFCs, scheduled posts, and "
        "structured forum workflows. `channel_id` must point to a forum parent "
        "channel, not a regular text channel."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "channel_id": {
                "type": "string",
                "description": "ID of the forum parent channel for the new thread.",
            },
            "title": {
                "type": "string",
                "description": "Title of the forum thread (1-100 characters).",
            },
            "content": {
                "type": "string",
                "description": "Body text of the initial message in the thread.",
            },
            "auto_archive_duration": {
                "type": "integer",
                "enum": [60, 1440, 4320, 10080],
                "description": (
                    "Minutes of inactivity before the thread auto-archives. "
                    "Allowed: 60 (1h), 1440 (1d), 4320 (3d), 10080 (7d). Default 1440."
                ),
            },
        },
        "required": ["channel_id", "title", "content"],
    },
}

SEND_EMBED_MESSAGE = {
    "name": "send_embed_message",
    "description": (
        "Send a Discord message containing one or more rich embeds (structured "
        "cards with titles, descriptions, fields, colors, and links). "
        "Use this tool for any Discord embed — do not fall back to shell/curl "
        "against the Discord API. Optionally attach plain `content` text and/or "
        "reply to an existing message via `reply_to_message_id`."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "channel_id": {
                "type": "string",
                "description": "ID of the text channel to post the message in.",
            },
            "embeds": {
                "type": "array",
                "minItems": 1,
                "items": {"type": "object"},
                "description": (
                    "Array of Discord embed objects. Must contain at least one embed. "
                    "Each embed.title <= 256 chars, embed.description <= 4096 chars."
                ),
            },
            "content": {
                "type": "string",
                "description": "Optional plain text to send alongside the embeds.",
            },
            "reply_to_message_id": {
                "type": "string",
                "description": "Optional message ID to reply to in the same channel.",
            },
        },
        "required": ["channel_id", "embeds"],
    },
}

CREATE_FORUM_POST = {
    "name": "create_forum_post",
    "description": (
        "Create a new forum thread (post) in a Discord forum channel. "
        "Use when the user wants to start a new topic in a forum-style channel. "
        "channel_id must point to a forum parent channel, not a regular text channel. "
        "The initial message body is sent as `content`."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "channel_id": {
                "type": "string",
                "description": "ID of the forum parent channel to create the thread in.",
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
        "Send a Discord message containing one or more rich embeds to a text channel. "
        "Use for structured messages (titles, fields, colors, links). "
        "Optionally attach plain `content` text and/or reply to an existing message."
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
                "description": "Optional plain-text content to send alongside the embeds.",
            },
            "reply_to_message_id": {
                "type": "string",
                "description": "Optional message ID to reply to in the same channel.",
            },
        },
        "required": ["channel_id", "embeds"],
    },
}

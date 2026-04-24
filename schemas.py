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

EDIT_MESSAGE = {
    "name": "edit_message",
    "description": (
        "Edit a Discord message previously sent by this bot. Update the text "
        "`content` and/or replace the `embeds` array. Use this to update status "
        "posts in place (e.g. 'deploying…' → 'deployed ✓') instead of spamming "
        "new messages. At least one of `content` or `embeds` must be provided. "
        "Discord only allows bots to edit their own messages."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "channel_id": {
                "type": "string",
                "description": "ID of the channel the message lives in.",
            },
            "message_id": {
                "type": "string",
                "description": "ID of the message to edit.",
            },
            "content": {
                "type": "string",
                "description": (
                    "New plain-text content (<= 2000 chars). "
                    "Omit to keep existing content."
                ),
            },
            "embeds": {
                "type": "array",
                "items": {"type": "object"},
                "description": (
                    "New embeds array, replaces existing embeds. "
                    "Omit to keep existing embeds."
                ),
            },
        },
        "required": ["channel_id", "message_id"],
    },
}

DELETE_MESSAGE = {
    "name": "delete_message",
    "description": (
        "Delete a Discord message. By default the plugin refuses to delete "
        "messages the bot did not author; set the environment variable "
        "DISCORD_EXT_ALLOW_DELETE_OTHERS=true to opt into moderation deletes "
        "(requires the bot to have the MANAGE_MESSAGES permission on the "
        "channel). Deletion is permanent."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "channel_id": {
                "type": "string",
                "description": "ID of the channel the message lives in.",
            },
            "message_id": {
                "type": "string",
                "description": "ID of the message to delete.",
            },
        },
        "required": ["channel_id", "message_id"],
    },
}

ADD_REACTION = {
    "name": "add_reaction",
    "description": (
        "Add an emoji reaction to a Discord message as this bot. Reacts as the "
        "bot itself — cannot react on behalf of other users. Use for "
        "lightweight acknowledgements, votes, or status signals without "
        "posting text. `emoji` accepts either a single unicode emoji (e.g. "
        "'👍', '🚀') or a custom emoji in `name:id` format (e.g. "
        "'partyparrot:123456789012345678')."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "channel_id": {
                "type": "string",
                "description": "ID of the channel the message lives in.",
            },
            "message_id": {
                "type": "string",
                "description": "ID of the message to react to.",
            },
            "emoji": {
                "type": "string",
                "description": (
                    "Unicode emoji or custom emoji in `name:id` format. "
                    "Do not URL-encode; the plugin encodes it before calling "
                    "Discord."
                ),
            },
        },
        "required": ["channel_id", "message_id", "emoji"],
    },
}

REMOVE_REACTION = {
    "name": "remove_reaction",
    "description": (
        "Remove an emoji reaction that this bot previously added to a Discord "
        "message. Only removes the bot's own reaction — does not affect other "
        "users' reactions. `emoji` format matches `add_reaction`."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "channel_id": {
                "type": "string",
                "description": "ID of the channel the message lives in.",
            },
            "message_id": {
                "type": "string",
                "description": "ID of the message to remove the reaction from.",
            },
            "emoji": {
                "type": "string",
                "description": (
                    "Unicode emoji or custom emoji in `name:id` format. "
                    "Do not URL-encode; the plugin encodes it before calling "
                    "Discord."
                ),
            },
        },
        "required": ["channel_id", "message_id", "emoji"],
    },
}

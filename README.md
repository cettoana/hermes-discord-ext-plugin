# hermes-discord-ext-plugin

Typed Discord tools for [Hermes](https://hermes-agent.nousresearch.com) agents — so the agent stays on the tool-call rails instead of escaping to shell + `curl` when it needs Discord features the built-in integration doesn't expose.

## Why this exists

Hermes's built-in `send_message` handles plain Discord messages and can implicitly create forum threads, but it doesn't expose rich embeds. In practice, when an agent needs an embed, it falls back to running `curl` in the terminal against the Discord API — which leaks `DISCORD_BOT_TOKEN` into shell history and logs, produces fragile nested-JSON calls, and hides the intent from Hermes's structured tool-call log.

This plugin gives the agent named, schema-validated tools for these cases. Even where the built-in technically works (forum posts), an explicit tool routes more reliably from the LLM's perspective — the schema name matches the user's verb, so the agent picks it without having to guess whether a generic tool will do the specific thing.

## Tools

- **`create_forum_post`** — create a forum thread with explicit control over title and auto-archive duration. Prefer this over the built-in when the title must be set exactly (not derived from the message body) or when the post needs a non-default archive window — RFCs, scheduled posts, structured forum workflows.
- **`send_embed_message`** — send rich embeds (title, description, fields, color, links) to a text channel, with optional plain content and reply target. Validates embed sizes client-side so size violations don't surface as opaque 400s from Discord.
- **`edit_message`** — edit a message the bot previously sent. Update the text `content` and/or replace the `embeds` array. Use to update status posts in place ("deploying…" → "deployed ✓") instead of spamming new messages.
- **`delete_message`** — delete a Discord message. **Self-gated by default:** refuses to delete messages the bot didn't author. Set `DISCORD_EXT_ALLOW_DELETE_OTHERS=true` to opt into moderation-style deletes.
- **`add_reaction`** / **`remove_reaction`** — add or remove an emoji reaction as the bot. Accepts unicode emoji (e.g. `👍`) or custom emoji in `name:id` format. Useful for lightweight acknowledgements, votes, or status signals without posting text.

The plugin reads the bot token from the `DISCORD_BOT_TOKEN` environment variable. Errors are returned as JSON with the HTTP status and Discord response body so the calling agent can debug 4xx responses.

## Install

### Option A: clone into the Hermes plugins directory

```bash
git clone https://github.com/cettoana/hermes-discord-ext-plugin.git \
  ~/.hermes/plugins/discord-ext
```

### Option B: install from a Git URL via the CLI

```bash
hermes plugins install cettoana/hermes-discord-ext-plugin
```

Then export your bot token (the plugin reads it from the env at call time):

```bash
export DISCORD_BOT_TOKEN="your-bot-token"
```

Restart Hermes (or run `/plugins` in a session) and you should see:

```
Plugins (1):  ✓ discord-ext v0.1.0 (2 tools, 0 hooks)
```

## Manage

| Action  | Command                              |
| ------- | ------------------------------------ |
| List    | `hermes plugins list`                |
| Enable  | `hermes plugins enable discord-ext`  |
| Disable | `hermes plugins disable discord-ext` |
| Update  | `hermes plugins update discord-ext`  |
| Remove  | `hermes plugins remove discord-ext`  |

## Example tool calls

### `create_forum_post`

```json
{
  "channel_id": "1234567890",
  "title": "RFC: new caching layer",
  "content": "Proposal: introduce a TTL-based in-memory cache in front of the DB layer...",
  "auto_archive_duration": 4320
}
```

Successful response:

```json
{
  "success": true,
  "thread_id": "9876543210",
  "thread_name": "RFC: new caching layer",
  "parent_id": "1234567890"
}
```

### `send_embed_message`

```json
{
  "channel_id": "1234567890",
  "content": "Heads up team:",
  "embeds": [
    {
      "title": "Deploy succeeded",
      "description": "Build #482 is live on production.",
      "color": 5763719,
      "fields": [
        { "name": "Commit", "value": "`a1b2c3d`", "inline": true },
        { "name": "Author", "value": "cettoana",  "inline": true }
      ]
    }
  ],
  "reply_to_message_id": "5555555555"
}
```

Successful response:

```json
{
  "success": true,
  "message_id": "9999999999",
  "channel_id": "1234567890"
}
```

## Known limits

- Requires a bot user that is a **member of the target guild** with the right permissions:
  - `create_forum_post`: `View Channel`, `Send Messages in Threads`, `Create Public Threads` on the forum channel.
  - `send_embed_message`: `View Channel`, `Send Messages`, `Embed Links` (and `Read Message History` if replying).
  - `edit_message`: bot can only edit its own messages (Discord enforces this).
  - `delete_message`: bot-authored messages by default; moderation deletes of others' messages require `MANAGE_MESSAGES` on the channel **and** `DISCORD_EXT_ALLOW_DELETE_OTHERS=true`.
  - `add_reaction` / `remove_reaction`: `Add Reactions` on the channel; `remove_reaction` only removes the bot's own reaction.
- **`DISCORD_EXT_ALLOW_DELETE_OTHERS`** — opt-in env var for moderation deletes. Safe default (unset / anything except `true`) keeps `delete_message` restricted to bot-authored messages. When set, the plugin skips the self-author check and lets Discord's permission system be the only gate.
- `auto_archive_duration` values `4320` and `10080` historically required a boosted guild; modern Discord allows them on all guilds, but a 400 may still surface if the guild has unusual settings.
- Discord enforces embed size limits (10 embeds per message, 6000 chars total, 25 fields per embed). Only `title`/`description` length are validated client-side; everything else is enforced by the Discord API and surfaced as a `Discord API error 400` with the original body in the error JSON.
- Rate limits are not currently retried — a 429 returns as `Discord API error 429` with the `retry_after` body so the caller can decide.
- No guild ID is required: posting is keyed on `channel_id`, and the bot must already have access to the parent guild.

## License

[MIT](LICENSE)

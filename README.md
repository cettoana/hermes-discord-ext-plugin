# hermes-discord-ext-plugin

A standalone [Hermes](https://hermes-agent.nousresearch.com) plugin that adds two Discord capabilities as agent tools.

## Features

- **`create_forum_post`** — create a new thread in a Discord forum channel via `POST /channels/{forum_id}/threads`.
- **`send_embed_message`** — send a rich-embed message to a text channel via `POST /channels/{channel_id}/messages`, with optional plain content and reply target.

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
- `auto_archive_duration` values `4320` and `10080` historically required a boosted guild; modern Discord allows them on all guilds, but a 400 may still surface if the guild has unusual settings.
- Discord enforces embed size limits (10 embeds per message, 6000 chars total, 25 fields per embed). Only `title`/`description` length are validated client-side; everything else is enforced by the Discord API and surfaced as a `Discord API error 400` with the original body in the error JSON.
- Rate limits are not currently retried — a 429 returns as `Discord API error 429` with the `retry_after` body so the caller can decide.
- No guild ID is required: posting is keyed on `channel_id`, and the bot must already have access to the parent guild.

## License

[MIT](LICENSE)

# Changelog

All notable changes to `discord-ext` will be documented here. Format loosely follows [Keep a Changelog](https://keepachangelog.com/).

## [0.2.0] — 2026-04-24

### Added
- **`edit_message`** — `PATCH /channels/{ch}/messages/{msg}`. Update `content` (<= 2000 chars) and/or replace `embeds`. At least one must be provided. Reuses the same embed size validation as `send_embed_message`.
- **`delete_message`** — `DELETE /channels/{ch}/messages/{msg}`. **Self-gated by default**: the plugin GETs `/users/@me` and the target message, and refuses to delete unless the author matches. Set the env var `DISCORD_EXT_ALLOW_DELETE_OTHERS=true` to opt into moderation-style deletes (requires the bot to have `MANAGE_MESSAGES` on the channel).
- **`add_reaction`** / **`remove_reaction`** — `PUT` / `DELETE` `/channels/{ch}/messages/{msg}/reactions/{emoji}/@me`. Accepts a unicode emoji or a custom emoji in `name:id` format. The plugin URL-encodes the emoji (preserving `:` for custom emoji) and rejects shapes containing path separators.

### Changed
- **Plugin structure:** `tools.py` split into a `tools/` package with `_client.py` (shared HTTP + validation helpers), `forums.py`, `messages.py`, `reactions.py`. Handlers and the `DISCORD_BOT_TOKEN_ENV` / `ALLOW_DELETE_OTHERS_ENV` constants are re-exported from `tools/__init__.py` so the plugin `__init__.py`'s `register(ctx)` and the tests see the same surface as before.
- **`__init__.py`:** tool registration now iterates a `_TOOLS` list instead of hand-rolled calls. Adding a tool is a single-line change.
- **Embed validation** extracted into a shared helper so `edit_message` and `send_embed_message` enforce the same limits without duplication.

### Security
- `delete_message` self-gate. Documented in the README's "Known limits" and CLAUDE.md's "Security" section.
- `emoji` input for reactions is validated and URL-encoded before being interpolated into the Discord API path. Rejects values containing `/`, `?`, or `#`, and rejects custom-emoji shapes that don't match `^[a-zA-Z0-9_]{2,32}:\d{15,20}$`.

### Tests
- New tests covering success paths, Discord API error passthroughs, per-tool validation rules (including the delete self-gate both with and without the flag), emoji URL-encoding correctness, and the bot-ID cache behavior.
- Full suite passes under Python 3.11 and 3.13 in CI.

## [0.1.0] — 2026-04-24

Initial release. Two tools:
- `create_forum_post` — `POST /channels/{forum_id}/threads` with explicit title and auto-archive duration.
- `send_embed_message` — `POST /channels/{channel_id}/messages` with rich embeds and optional content/reply.

Stdlib-only Python (urllib + json), MIT licensed, ruff-linted, CI on Python 3.11 and 3.13.

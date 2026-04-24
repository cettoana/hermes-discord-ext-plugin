# CLAUDE.md

Guidance for Claude Code (and future contributors) when working in this repo.

## What this repo is

A standalone [Hermes](https://hermes-agent.nousresearch.com) plugin (`discord-ext`) that extends the built-in Discord integration with additional tools across forums, messages, and reactions. The authoritative tool inventory lives in `plugin.yaml` (`provides_tools`) and `CHANGELOG.md` — check there rather than duplicating the list here. Designed to grow as more Discord API gaps surface.

This is **not** a fork of Hermes core. Do not edit Hermes runtime files — every change lives in this repo and is loaded by Hermes via the plugin system.

## Authoritative reference

**Always consult the official plugin guide before changing the manifest, registration, or handler contract:**

- Plugin guide: <https://hermes-agent.nousresearch.com/docs/guides/build-a-hermes-plugin>
- CLI reference: <https://hermes-agent.nousresearch.com/docs/reference/cli-commands>

Use `WebFetch` to pull the latest version of these pages before making structural changes — the spec evolves, and stale assumptions are the most common source of plugin bugs.

## Plugin contract (must follow)

These rules come from the official guide and are non-negotiable for the plugin to load:

1. **File layout** at the repo root: `plugin.yaml`, `__init__.py`, `schemas.py`, and a `tools/` package (v0.1 used a flat `tools.py`; either is acceptable per the Hermes spec).
2. **`__init__.py`** exposes `def register(ctx):` and wires tools via `ctx.register_tool(name=, toolset=, schema=, handler=)`.
3. **Handler signature** is `def handler(args: dict, **kwargs) -> str` — `**kwargs` is mandatory for forward compat.
4. **Always return a JSON string.** Success and errors alike. Never raise — wrap everything in `try/except` and return `json.dumps({"error": ...})`.
5. **Schema `description` fields** are how the LLM decides when to call the tool. Be specific about *when* to use it, not just *what* it does.
6. **Env vars** declared in `plugin.yaml` under `requires_env` (rich format with `name`, `description`, `secret: true` for tokens). Read them at call time via `os.environ.get(...)`, never hardcode.

## Project-specific conventions

- **Stdlib only.** No `requests`, no `discord.py`, no third-party deps. Use `urllib.request` / `urllib.error` / `json` / `os`.
- **All HTTP goes through `tools._client._request`.** It centralizes auth headers, JSON encoding, and HTTPError → error-JSON mapping. New tools should use it rather than calling `urlopen` directly.
- **Discord API base is v10** (`https://discord.com/api/v10`). Don't pin to a different version without a migration note.
- **Error JSON for API failures must include `status` and `body`** so callers can debug 4xx responses without re-running.
- **No comments explaining what code does.** Only add a comment when the *why* is non-obvious (a Discord quirk, a permission gotcha, a workaround for a known bug).

## Adding a new tool

1. Verify the gap. Before writing code, confirm neither Hermes's built-in `send_message` (`tools/send_message_tool.py` in Hermes core) nor the `discord_server` tool (`tools/discord_tool.py`) already exposes this action. v0.2 audited the overlap — see `CHANGELOG.md`. Don't duplicate a built-in.
2. Add the schema to `schemas.py` with a precise `description` (when to use, what `channel_id` must be, any size limits, *when to prefer this over the built-in*).
3. Add the handler to the right domain file in `tools/` (`forums.py`, `messages.py`, `reactions.py`, or a new one for a new domain). Validate inputs first, then call `_request`, then shape the success JSON. Apply `@_safe_handler`.
4. Re-export the handler from `tools/__init__.py` and add it to the `_TOOLS` list in the plugin root `__init__.py`.
5. Add unit tests in `tests/`: at minimum a success path, an API error passthrough, and one validation failure.
6. Update `README.md` features list (and `Known limits` if there's a new permission or env var), `plugin.yaml` (`provides_tools`, `requires_env` if applicable), and `CHANGELOG.md`.
7. Run `ruff check . && ruff format --check . && python -m unittest discover tests` — must stay green.

## Security

Every new tool should pass a blast-radius check:

| Concern | What to verify |
|---|---|
| Token exposure | Token only appears in the `Authorization` header. Never logged, never serialized into error JSON. Error bodies echo the Discord *response*, not the request. |
| Path injection | Any user-supplied value interpolated into the URL path must be type-checked (`_require_str`) and — for things like emoji — rejected if it contains `/`, `?`, or `#`. URL-encode with `urllib.parse.quote` when passing through `name:id`-style composite values. |
| Destructive actions | If the tool destroys or mutates state (`delete_message`, future `bulk_delete`, moderation ops), default to a self-gate. Pattern: `GET /users/@me` for the bot ID, `GET` the target to check ownership, refuse unless ownership matches. Provide an explicit env-var opt-out (see `DISCORD_EXT_ALLOW_DELETE_OTHERS`). |
| PII in error bodies | Discord's 400 responses can echo user content back. The error JSON surfaces it. Document in README that consuming apps should redact if they forward error bodies to users. |
| Rate-limit retries | Do not retry 429 transparently. Return the `retry_after` payload and let the agent / caller decide. Hidden retries are how prompt injection becomes a DoS. |

Blast radius summary per tool:

| Tool | Reversible? | Blast radius | Mitigation |
|---|---|---|---|
| `create_forum_post` | Yes (delete thread) | Low — visible new post | None needed |
| `send_embed_message` | Yes (delete / edit) | Low — visible new post | None needed |
| `edit_message` | Discord shows "(edited)" | Medium — can rewrite own past posts | Discord enforces own-only |
| `delete_message` | **No** | High with `MANAGE_MESSAGES` | Self-gate + `DISCORD_EXT_ALLOW_DELETE_OTHERS` opt-in |
| `add_reaction` / `remove_reaction` | Yes | Very low | Emoji validation + URL-encoding |

## Testing

- `python -m unittest discover tests` runs the full suite (`test_tools.py` covers v0.1 tools, `test_v2_tools.py` covers v0.2).
- Tests must not hit the real Discord API. Patch `tools._client.urllib.request.urlopen` with `unittest.mock`.
- Token-missing paths must be covered for every new tool.

## Linting & formatting

Ruff handles both. Install once: `pip install "ruff>=0.6"` (or `pip install -e ".[dev]"`).

- `ruff check .` — lint (run before every commit).
- `ruff check --fix .` — lint with autofixes.
- `ruff format .` — format.
- `ruff format --check .` — verify formatting without writing (what CI runs).

Config lives in `pyproject.toml` (line length 88, target Python 3.11, rule set: `E`, `F`, `I`, `B`, `SIM`, `UP`). Tests have `E501` relaxed.

CI (`.github/workflows/ci.yml`) runs `ruff check`, `ruff format --check`, and the unittest suite on every push/PR to `master`/`main`. Keep all three green.

## Local install / iteration

```bash
ln -s "$PWD" ~/.hermes/plugins/discord-ext
export DISCORD_BOT_TOKEN="..."
hermes   # /plugins should list discord-ext
```

Restart Hermes after changing `plugin.yaml` or `register()`. Pure handler-body changes are picked up on next tool call.

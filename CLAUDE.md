# CLAUDE.md

Guidance for Claude Code (and future contributors) when working in this repo.

## What this repo is

A standalone [Hermes](https://hermes-agent.nousresearch.com) plugin (`discord-ext`) that extends the built-in Discord integration with additional tools. Currently ships `create_forum_post` and `send_embed_message`; designed to grow over time as more Discord API gaps are filled.

This is **not** a fork of Hermes core. Do not edit Hermes runtime files — every change lives in this repo and is loaded by Hermes via the plugin system.

## Authoritative reference

**Always consult the official plugin guide before changing the manifest, registration, or handler contract:**

- Plugin guide: <https://hermes-agent.nousresearch.com/docs/guides/build-a-hermes-plugin>
- CLI reference: <https://hermes-agent.nousresearch.com/docs/reference/cli-commands>

Use `WebFetch` to pull the latest version of these pages before making structural changes — the spec evolves, and stale assumptions are the most common source of plugin bugs.

## Plugin contract (must follow)

These rules come from the official guide and are non-negotiable for the plugin to load:

1. **File layout** at the repo root: `plugin.yaml`, `__init__.py`, `schemas.py`, `tools.py`.
2. **`__init__.py`** exposes `def register(ctx):` and wires tools via `ctx.register_tool(name=, toolset=, schema=, handler=)`.
3. **Handler signature** is `def handler(args: dict, **kwargs) -> str` — `**kwargs` is mandatory for forward compat.
4. **Always return a JSON string.** Success and errors alike. Never raise — wrap everything in `try/except` and return `json.dumps({"error": ...})`.
5. **Schema `description` fields** are how the LLM decides when to call the tool. Be specific about *when* to use it, not just *what* it does.
6. **Env vars** declared in `plugin.yaml` under `requires_env` (rich format with `name`, `description`, `secret: true` for tokens). Read them at call time via `os.environ.get(...)`, never hardcode.

## Project-specific conventions

- **Stdlib only.** No `requests`, no `discord.py`, no third-party deps. Use `urllib.request` / `urllib.error` / `json` / `os`.
- **All HTTP goes through `tools._request`.** It centralizes auth headers, JSON encoding, and HTTPError → error-JSON mapping. New tools should use it rather than calling `urlopen` directly.
- **Discord API base is v10** (`https://discord.com/api/v10`). Don't pin to a different version without a migration note.
- **Error JSON for API failures must include `status` and `body`** so callers can debug 4xx responses without re-running.
- **No comments explaining what code does.** Only add a comment when the *why* is non-obvious (a Discord quirk, a permission gotcha, a workaround for a known bug).

## Adding a new tool

1. Add the schema to `schemas.py` with a precise `description` (when to use, what `channel_id` must be, any size limits).
2. Add the handler to `tools.py`. Validate inputs first, then call `_request`, then shape the success JSON.
3. Register it in `__init__.py` under the `discord` toolset.
4. Add unit tests in `tests/test_tools.py`: at minimum a success path, an API error path, and one validation failure.
5. Update `README.md` features list and add an example tool call.
6. Run `python -m unittest tests.test_tools -v` — must stay green.

If the tool count grows past ~5, consider extracting `discord_client.py` and splitting `tools.py` by domain (messages / forums / moderation). Don't pre-refactor.

## Testing

- `python -m unittest tests.test_tools -v` runs the full suite.
- Tests must not hit the real Discord API. Patch `tools.urllib.request.urlopen` with `unittest.mock`.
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

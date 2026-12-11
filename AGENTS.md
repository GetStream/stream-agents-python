# AGENTS.md

The Python SDK for Stream's agents backend (`core/`, including the Stream router client at
`core/stream_agents/plugins/stream/`) and the provider plugins (`plugins/`). The router and its
API live in [GetStream/Agents](https://github.com/GetStream/Agents).

To build a plugin, read [docs/ai/instructions/ai-plugin.md](docs/ai/instructions/ai-plugin.md)
and the other guides in `docs/ai/instructions/`.

## Commands

Python commands all use `uv`. Never `python -m`. If you hit dependency issues, stop and ask.

```bash
uv run --no-sync dev.py check              # ruff + mypy + unit tests
uv run --no-sync pytest -m "not integration"
uv run --no-sync pytest -m "integration"   # needs .env secrets
uv run --no-sync ruff check .
uv run --no-sync ruff format .
uv run --no-sync mypy
uv run core/generate_stream.py             # after a new api/openapi.yaml
```

`--no-sync` avoids a uv panic in sandboxed environments. `core/generate_stream.py` is a
standalone uv script with inline metadata: `uv run <script>` does not resolve the workspace.

## The spec

`api/openapi.yaml` is a copy of `acceleration/api/openapi.yaml` in GetStream/Agents. Never edit
it by hand, and never edit `core/stream_agents/plugins/stream/_generated/`. Copy the
router's file, regenerate, and commit both.

## Testing

- Framework: pytest. Never mock.
- `@pytest.mark.asyncio` is not needed (asyncio_mode = auto).
- Integration tests use `@pytest.mark.integration`.
- NEVER adjust `sys.path`.
- Keep the unit tests for one class in one test class (tests for `Agent` go in `TestAgent`).
- Test behavior, not calling a path. Assert on outputs and state; never observe method calls.
- Use `pytest.fixture` for test setup, not helper methods.
- Every new test catches a defect you can name. If a plausible broken implementation still
  passes, fix the test or drop it.
- A regression test fails before the fix; if you could not check that, say why.
- Never weaken or delete a meaningful test to get green.
- Wait for async state with a deadline, not a sleep.

## Python rules

- Never use `from __future__ import annotations`.
- Prefer specific exceptions if they are known. If the type is not clear, `except Exception as e`
  is fine.
- Avoid `getattr`, `hasattr`, `delattr`, `setattr`; prefer normal attribute access.
- Docstrings: Google style, short. No section comments like `# -- some section --`.
- Use `logger.exception()` for an error with a traceback.
- No local imports; import at the top of the module. Avoid `# type: ignore` and `Any`.
- Imports: stdlib, third-party, local package, relative. `TYPE_CHECKING` for imports only
  annotations need. Never import from a private module (`_foo`) outside its own package.
- Private attributes and methods start with `_`. Type annotations everywhere, modern syntax.
- Module-level `logger = logging.getLogger(__name__)`. In hot paths, guard debug logging with
  `logger.isEnabledFor(logging.DEBUG)`.
- Async-first lifecycle (`start`/`stop`, `__aenter__`/`__aexit__`); clean up in `finally`.
- Method order: `__init__`, lifecycle, properties, public methods, private helpers, dunders.

## Plugins

- In every `plugins/*/pyproject.toml`, the wheel target is `packages = ["stream_agents"]`.
  Listing `"."` pulls `tests/`, `README.md` and `example/` into the published wheel.
- Each plugin keeps `readme = "README.md"` in `[project]` and a `README.md` beside its
  `pyproject.toml`, so PyPI renders a description page.

## Code style

- Smallest possible diff. Prefer deleting code over adding it.
- Match the style and abstraction level of surrounding code.
- Fix root causes, not symptoms. No try/except, silent defaults or sleeps to hide bugs.
- Background work, queues, retries and caches need an owner, a bound and a shutdown.
- Never invent results or say a check passed that you did not run.

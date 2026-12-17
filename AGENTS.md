# AGENTS.md

Python SDK for Stream's agents backend (`stream-agents` on PyPI) and provider plugins
(`stream-agents-plugins-*`). The router and canonical API spec live in
[GetStream/Agents](https://github.com/GetStream/Agents). For plugin authoring, see
`docs/ai/instructions/ai-plugin.md`.

## Layout

| Path | What it is |
| --- | --- |
| `core/stream_agents/core/` | Agent runtime, `FunctionRegistry`, edge/audio/video primitives |
| `core/stream_agents/plugins/stream/` | Bundled Stream router client (`stream.Client`, `Agent`, `Router`, `Phone`, `Dispatch`, `_ws.py`) |
| `core/stream_agents/plugins/stream/_generated/` | OpenAPI-generated HTTP client and models. Never edit by hand |
| `plugins/<name>/` | Provider plugins (`openai`, `gemini`, `deepgram`, ...), each its own workspace member |
| `tests/` | Core and bundled `stream` (`tests/stream/`) unit and integration tests |
| `api/openapi.yaml` | Copy of `acceleration/api/openapi.yaml` from `GetStream/Agents`. Never edit by hand |
| `dev.py` | Repo CLI for checks, linting, mypy, version checks and codegen |

`stream_agents/` and `stream_agents/plugins/` are PEP 420 namespace packages (no `__init__.py`),
so external `stream-agents-plugins-*` packages coexist with the bundled `stream` plugin.

## Conventions

- **Python >= 3.11.** Use modern typing (`str | None`, `list[str]`); never use `from __future__ import annotations`.
- **Public API:** Generated models (`_generated/models`) may appear in public signatures; generated operations stay internal behind `Client`, `Agent`, `Router`, `Phone`, etc.
- **Errors & retries:** Surface router refusals as `RouterError`. Only retry a `403 wrong_region` once against the regional URL; do not add unbounded or unowned HTTP retries.
- **Style:** Google-style docstrings, top-level imports (stdlib / third-party / local / relative; `TYPE_CHECKING` for type-only), private `_` prefix, no `getattr`/`hasattr` hacks, avoid `Any` and `# type: ignore`.
- **Lifecycle:** Async-first (`start`/`stop`, `__aenter__`/`__aexit__`), clean up in `finally`, bound every queue/retry/background task. Smallest possible diff.

## Comments and docstrings

Write plain technical English for a reader who doesn't know this codebase. Clarity beats brevity.

- **First line:** say what it does with the standard term (transfer, retry, cache), not a metaphor or a pitch.
- **Real names:** "phone provider", "the new number", "the person on the call". Not "vendor", "the human", "leg". Field names that come from the API (`vendor_call_id`) stay as they are.
- **For the user:** describe a type or an argument by what it is for the person who calls the API, not by the internal code path that produces it. Write "`InboundCall`: an incoming phone call. A person dialed a phone number, and the agent answers the call", not "an `InboundCall`, which `Dispatch` passes to the handler of `@dispatch.wait_for_call()`".
- **Exact constraints:** state the real rule, not a vague one. Write "The phone number to call from, in E.164 format. It must be a number that the customer owns", not "One of your numbers".
- **Connected sentences** that show order and cause ("creates... when... then"). No fragments like "A transfer is a second call."
- **No punchy closers or aphorisms** ("nothing is lost", "None of that is fast"). If there is a fact behind one, state it literally.
- **Comment WHY, not WHAT.** Don't narrate edits or the task.
- **Facts:** describe only behavior that the code has. For router behavior, check the router code in [GetStream/Agents](https://github.com/GetStream/Agents) (for example, what a response contains and when a call returns).
- **Exception messages:** state the limit that the caller hit, not how the code works inside. Write "voicemail handling is available only for remote pipelines", not "voicemail handling is done by a pipeline that runs remotely": the first tells the caller what is not allowed, and the second states a fact from which the caller must work out the error. When the fix is not obvious, add it after the limit ("…, e.g. Agent(config=...)").
- **Avoid:** robust, seamless, comprehensive, leverage, utilize, "This function".
- **No "place"/"placed" for phone calls** in names, docstrings, comments, log messages and error messages. Write "make a call" or "create a call", `phone_call` for a local variable, and "response" for what the router returns. Generated names (`PlacedCall`, `place_phone_call`) stay.

Bad:

```python
"""Bring a human onto this call.

A transfer is a second call. The vendor dials the human and routes the answer
into the same Stream call. Then the agent can leave. The person on the call is
never moved. If nobody answers, nothing is lost.
"""
```

Good:

```python
"""Transfer an active phone call.

Transfer creates a second call under the hood. The phone provider dials the
new number, and when the person answers, the router routes the call into the
same Stream call. After the person joins, the agent can leave the call. The
person on the call is never moved. If the new number doesn't answer, the
original call continues.
"""
```

## Dependency management

- Always use `uv` — never `python -m` or `pip`. Keep dependencies current without breaking the public API.
- Root `pyproject.toml` defines the uv workspace; `core/pyproject.toml` holds core and bundled `stream` dependencies plus plugin extras.
- Every `plugins/*/pyproject.toml` must declare `requires-python = ">=3.11"`, `packages = ["stream_agents"]`, and `readme = "README.md"` (with a `README.md` beside it).
- After changing dependencies, run `uv lock`, `uv run --no-sync dev.py validate-extras`, and `uv run --no-sync dev.py check-python-versions 3.11` (CI checks 3.11–3.14).

## Code generation

`core/generate_stream.py` regenerates `core/stream_agents/plugins/stream/_generated/` from `api/openapi.yaml` using `openapi-python-client` and `core/templates/` (filtering out `Staff` and SSE operations; WebSockets live in `_ws.py`).

To take a new spec, run `scripts/update-spec <tag>` with a router tag (`accelerate-vX.Y.Z`). The script writes `api/openapi.yaml` and `.spec-version` (the tag and its commit), and regenerates the client. Commit all three.

```bash
scripts/update-spec accelerate-vX.Y.Z                           # take the spec of a router tag and generate
uv run --no-sync dev.py generate                                # fetch latest from GetStream/Agents main and generate
uv run --no-sync dev.py generate https://example.com/spec.yaml  # fetch from an HTTP(S) URL and generate
uv run --no-sync dev.py generate ../Agents/acceleration/api/openapi.yaml  # copy from a local path and generate
uv run core/generate_stream.py                                  # regenerate offline from committed api/openapi.yaml (CI)
```

The `dev.py generate` forms are for a test with a spec that has no tag. They do not change `.spec-version`, so do not commit a spec that they wrote. CI regenerates from the committed spec and fails on any diff.

## Releasing

Versions come from git tags via `setuptools-scm`. Currently only `stream-agents` (`core/`) is published to PyPI.

1. Land changes on `main` via PR (ensure `CI (Python)`, `Python compatibility check`, and `Release check` are green).
2. Create a non-prerelease GitHub Release tagged `vX.Y.Z` on `main` (`gh release create vX.Y.Z --target main --generate-notes`).
3. `.github/workflows/release.yml` builds `stream-agents`, verifies tag/wheel versions, publishes via PyPI OIDC Trusted Publishing (`pypi` environment), and runs `.github/scripts/quickstart-smoke.sh` against PyPI.
4. Never move or delete a published version — cut a patch release (`vX.Y.(Z+1)`) instead.

## Testing and development

```bash
uv run --no-sync dev.py check              # ruff + validate-extras + mypy + mypy-plugins + unit tests
uv run --no-sync pytest -m "not integration"
uv run --no-sync pytest -m "integration"   # requires provider keys in .env
uv run --no-sync ruff check . && uv run --no-sync ruff format --check .
uv run --no-sync dev.py mypy && uv run --no-sync dev.py mypy-plugins
```

- Use `--no-sync` in sandboxed environments; never adjust `sys.path`.
- Framework: `pytest` with `asyncio_mode = auto` (no `@pytest.mark.asyncio` needed). Never mock — test behavior and state using local stand-ins (`tests/stream/`), fixtures, and deadline waits rather than sleeps.
- Keep unit tests for one class in one test class (`TestAgent`); every new test should catch a named defect.

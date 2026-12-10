# Stream Agents for Python

The Python SDK for agents that run in Stream's backend, and its provider plugins.

| Path | What it is |
| --- | --- |
| `core/` | The SDK: `Agent`, `Runner` and the plugin contracts. See [core/README.md](core/README.md) |
| `plugins/stream/` | The client for the router: sessions, tools, dispatch, folder sync. See [plugins/stream/README.md](plugins/stream/README.md) |
| `plugins/` | One package per provider (OpenAI, Gemini, Deepgram, ...). See [plugins/README.md](plugins/README.md) |
| `tests/` | The core's tests. Each plugin has its own `tests/` |
| `api/openapi.yaml` | A copy of the router's spec, which `plugins/stream` is generated from |

The router and its API live in [GetStream/Agents](https://github.com/GetStream/Agents), with
runnable examples in its `examples/`.

## Development

One [uv](https://docs.astral.sh/uv/) workspace holds the core and every plugin.

```bash
uv sync
uv run dev.py check                       # ruff, mypy and the unit tests
uv run pytest -m "not integration"
uv run pytest -m "integration"            # needs provider credentials in .env
uv run plugins/stream/generate.py         # after a new api/openapi.yaml
```

To take a new spec, copy the router's `acceleration/api/openapi.yaml` over `api/openapi.yaml`,
regenerate, and commit both.

## Releases

A GitHub release tagged `vX.Y.Z` on `main` publishes the packages to PyPI
(`.github/workflows/release.yml`). Run the "Release check" workflow first: it builds every
package at the version without publishing.

## License

See [LICENSE](LICENSE).

# Stream Agents for Python

The Python SDK for agents that run in Stream's backend, and its provider plugins.

| Path | What it is |
| --- | --- |
| `core/` | The `stream-agents` package: `Agent`, `Runner`, plugin contracts, and the Stream router client (`stream_agents.plugins.stream`). See [core/README.md](core/README.md) |
| `plugins/` | One package per provider (OpenAI, Gemini, Deepgram, ...). See [plugins/README.md](plugins/README.md) |
| `tests/` | Core and Stream client tests. Each plugin has its own `tests/` |
| `api/openapi.yaml` | A copy of the router's spec, which `core/stream_agents/plugins/stream/_generated` is generated from |

The router and its API live in [GetStream/Agents](https://github.com/GetStream/Agents), with
runnable examples in its `examples/`.

## Development

One [uv](https://docs.astral.sh/uv/) workspace holds the core and every plugin.

```bash
uv sync
uv run dev.py check                       # ruff, mypy and the unit tests
uv run pytest -m "not integration"
uv run pytest -m "integration"            # needs provider credentials in .env
uv run core/generate_stream.py            # after a new api/openapi.yaml
```

To take a new spec, run the script with a router tag:

```bash
scripts/update-spec accelerate-vX.Y.Z
```

The script writes `api/openapi.yaml` and `.spec-version` (the tag and its commit), and
regenerates the client. Commit all three.

## Releases

A GitHub release tagged `vX.Y.Z` on `main` publishes the packages to PyPI
(`.github/workflows/release.yml`). Run the "Release check" workflow first: it builds every
package at the version without publishing.

## License

See [LICENSE](LICENSE).

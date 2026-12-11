#!/usr/bin/env python
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""Regenerate the HTTP client from the acceleration OpenAPI spec.

The spec at ``api/openapi.yaml`` is a copy of the router's ``acceleration/api/openapi.yaml`` in
GetStream/Agents, the source of truth for both sides: Go generates its server from it and this
generates the Python client. The output is committed
so installing the plugin needs no code generation, and running this after changing the spec
is what keeps the two in step.

WebSockets are not generated. OpenAPI cannot describe a socket past the upgrade, so the
events and modality streams are hand-written in ``_ws.py``. SSE operations are also
excluded: the generated HTTP client buffers entire responses and cannot consume an
open-ended event stream. The dashboard consumes agent logs using EventSource. Operations
tagged ``Staff`` are Stream's own and are left out as well.

Usage:
    uv run core/generate_stream.py                        # regenerate from committed api/openapi.yaml
    uv run core/generate_stream.py --update               # fetch latest from GetStream/Agents main
    uv run core/generate_stream.py --from <url-or-path>   # fetch from HTTP(S) URL or local file path
"""

import argparse
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml

CORE = Path(__file__).parent
SPEC = CORE.parent / "api" / "openapi.yaml"
PACKAGE = CORE / "stream_agents" / "plugins" / "stream"
GENERATED = PACKAGE / "_generated"
STAFF_TAG = "Staff"
DEFAULT_SPEC_URL = "https://raw.githubusercontent.com/GetStream/Agents/main/acceleration/api/openapi.yaml"
# Templates that replace the generator's own: an enum read from an answer keeps a value this
# client does not list yet, rather than raising, so a router that adds one breaks no reader.
TEMPLATES = CORE / "templates"

CONFIG = """
project_name_override: _generated
package_name_override: _generated
"""


def load_spec_source(source: str) -> bytes:
    """Read an OpenAPI spec from an HTTP(S) URL or a local file path."""
    if source.startswith(("http://", "https://")):
        req = urllib.request.Request(
            source, headers={"User-Agent": "stream-agents-python-codegen"}
        )
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.read()
    path = Path(source).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"spec file not found: {path}")
    return path.read_bytes()


def update_spec(source: str) -> None:
    """Validate and write a spec from ``source`` into ``api/openapi.yaml``."""
    raw = load_spec_source(source)
    parsed = yaml.safe_load(raw)
    if not isinstance(parsed, dict) or "openapi" not in parsed or "paths" not in parsed:
        raise ValueError(
            f"source does not look like an OpenAPI YAML document: {source}"
        )
    SPEC.parent.mkdir(parents=True, exist_ok=True)
    if not source.startswith(("http://", "https://")):
        src_path = Path(source).expanduser().resolve()
        if src_path == SPEC.resolve():
            return
    SPEC.write_bytes(raw)
    print(f"updated {SPEC.relative_to(CORE.parent)} from {source}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Regenerate the stream plugin HTTP client from api/openapi.yaml."
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--update",
        action="store_true",
        help=f"Fetch the latest spec from {DEFAULT_SPEC_URL} before generating.",
    )
    group.add_argument(
        "--from",
        dest="source",
        metavar="URL_OR_PATH",
        help="Fetch the spec from an HTTP(S) URL or copy from a local file path before generating.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    source = DEFAULT_SPEC_URL if args.update else args.source
    if source:
        try:
            update_spec(source)
        except (
            OSError,
            urllib.error.URLError,
            yaml.YAMLError,
            ValueError,
        ) as exc:
            print(f"failed to load spec from {source}: {exc}", file=sys.stderr)
            return 1

    if not SPEC.exists():
        print(f"no spec at {SPEC}", file=sys.stderr)
        return 1

    work = CORE / ".codegen"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()

    # The generator treats text/event-stream as a finite string response, which
    # would buffer indefinitely. Keep streaming endpoints out of the REST client.
    # Operations tagged Staff (/v1/ops/*, /v1/manage/*) are Stream's own, reached
    # with a staff key and never by a customer, so they stay out too.
    document = yaml.safe_load(SPEC.read_text())
    for path, item in list(document["paths"].items()):
        for method, operation in list(item.items()):
            if not isinstance(operation, dict):
                continue
            if STAFF_TAG in operation.get("tags", []) or any(
                "text/event-stream" in response.get("content", {})
                for response in operation.get("responses", {}).values()
            ):
                del item[method]
        if not item:
            del document["paths"][path]
    keep_released_order(document["components"]["schemas"], released_orders())
    http_spec = work / "http-openapi.yaml"
    http_spec.write_text(yaml.safe_dump(document, sort_keys=False))

    config = work / "config.yaml"
    config.write_text(CONFIG)

    result = subprocess.run(
        [
            "uvx",
            "--from",
            "openapi-python-client==0.29.1",
            "openapi-python-client",
            "generate",
            "--path",
            str(http_spec),
            "--config",
            str(config),
            "--custom-template-path",
            str(TEMPLATES),
            "--output-path",
            str(work / "out"),
            "--overwrite",
            "--meta",
            "none",
        ],
        cwd=work,
    )
    if result.returncode != 0:
        return result.returncode

    shutil.rmtree(GENERATED, ignore_errors=True)
    shutil.move(str(work / "out"), str(GENERATED))
    shutil.rmtree(work, ignore_errors=True)

    print(f"regenerated {GENERATED.relative_to(CORE.parent)}")
    return 0


def released_orders() -> dict[str, list[str]]:
    """The wire names of each committed model's fields, in the order its attrs class takes them.

    from_dict pops every field in that order, under its wire name.
    """
    orders: dict[str, list[str]] = {}
    for path in (GENERATED / "models").glob("*.py"):
        source = path.read_text()
        named = re.search(r"^class (\w+)", source, re.MULTILINE)
        if named:
            orders[named.group(1)] = re.findall(r'd\.pop\("([^"]+)"', source)
    return orders


def keep_released_order(schemas: dict, orders: dict[str, list[str]]) -> None:
    """Puts each schema's properties in the order its committed model takes them, new ones last.

    The spec lists properties alphabetically and an attrs class takes its fields positionally,
    required ones first, in the spec's order. A new property would otherwise shift those after
    it, and a positional call written against an earlier release would pass its arguments to
    the wrong fields.
    """
    for name, schema in schemas.items():
        released = orders.get(name)
        properties = schema.get("properties")
        if not released or not isinstance(properties, dict):
            continue
        place = {wire: index for index, wire in enumerate(released)}
        schema["properties"] = dict(
            sorted(properties.items(), key=lambda item: place.get(item[0], len(place)))
        )


if __name__ == "__main__":
    raise SystemExit(main())

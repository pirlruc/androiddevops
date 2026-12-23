#!/usr/bin/env python3
"""Fail when a CycloneDX component uses a denied SPDX license (SC-LIC-001).

Nested components (a component's own `components`) are checked too. A bill
that is not UTF-8 JSON in the CycloneDX shape exits 2, not with a traceback.
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Iterator
from pathlib import Path


class InvalidBom(ValueError):
    """The input is not UTF-8 JSON in the CycloneDX shape this gate reads."""


def _seq(value: object, what: str) -> list:
    """Return value when it is a JSON array, [] when it is absent."""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    raise InvalidBom(f"{what} is {type(value).__name__}, not an array")


def _obj(value: object, what: str) -> dict:
    """Return value when it is a JSON object."""
    if isinstance(value, dict):
        return value
    raise InvalidBom(f"{what} is {type(value).__name__}, not an object")


def load_bom(data: bytes) -> dict:
    """Decode CycloneDX bytes. Raise InvalidBom instead of a traceback."""
    try:
        document = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise InvalidBom(str(exc) or type(exc).__name__) from exc
    return _obj(document, "the bill")


def components(document: dict) -> Iterator[dict]:
    """Yield every component, nested ones included, without recursion."""
    stack = list(reversed(_seq(document.get("components"), "components")))
    while stack:
        component = _obj(stack.pop(), "a component")
        yield component
        stack.extend(reversed(_seq(component.get("components"), "components")))


def excluded() -> set[str]:
    """Return package names skipped via LICENSE_GATE_EXCLUDE."""
    raw = os.environ.get("LICENSE_GATE_EXCLUDE", "")
    return {part.strip() for part in raw.split(",") if part.strip()}


def deny_list() -> list[str]:
    """Return lowercase deny substrings from LICENSE_DENY_LIST."""
    raw = os.environ.get(
        "LICENSE_DENY_LIST",
        '["AGPL-3.0","SSPL-1.0","BUSL-1.1","Commons-Clause","CC-BY-NC"]',
    )
    parsed = json.loads(raw)
    if not isinstance(parsed, list):
        raise TypeError("LICENSE_DENY_LIST must be a JSON array")
    return [item.lower().strip() for item in parsed if isinstance(item, str) and item.strip()]


def license_ids(component: dict) -> list[str]:
    """Return SPDX ids and names declared on one component."""
    found: list[str] = []
    for entry in _seq(component.get("licenses"), "licenses"):
        entry = _obj(entry, "a licenses entry")
        node = entry.get("license") or entry.get("expression") or {}
        if isinstance(node, str):
            found.append(node)
        elif isinstance(node, dict):
            found.append(str(node.get("id") or node.get("name") or ""))
        else:
            raise InvalidBom(f"a license is {type(node).__name__}")
    return [item for item in found if item]


def denied_hits(document: dict, denied: list[str], skip: set[str]) -> list[str]:
    """Return `name: license` for each non-excluded component on the deny list."""
    hits: list[str] = []
    for component in components(document):
        name = str(component.get("name") or component.get("bom-ref") or "unknown")
        if name in skip:
            continue
        for license_id in license_ids(component):
            lowered = license_id.lower()
            if any(item in lowered for item in denied):
                hits.append(f"{name}: {license_id}")
    return hits


def main() -> int:
    """Return 0 when no non-excluded component matches the deny list."""
    if len(sys.argv) != 2:
        print("usage: check-cyclonedx-licenses.py <bom.json>", file=sys.stderr)
        return 2
    try:
        hits = denied_hits(load_bom(Path(sys.argv[1]).read_bytes()), deny_list(), excluded())
    except InvalidBom as exc:
        print(f"error: invalid CycloneDX {sys.argv[1]}: {exc}", file=sys.stderr)
        return 2
    if hits:
        print("denied licenses:", file=sys.stderr)
        for hit in hits:
            print(f"  {hit}", file=sys.stderr)
        return 1
    print("no denied licenses")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

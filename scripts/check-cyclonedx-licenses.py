#!/usr/bin/env python3
"""Fail when a CycloneDX component uses a denied SPDX license (SC-LIC-001).

A bill with no component, or a component with no licence data, fails too: the
gate then judged nothing (CI-073). LICENSE_GATE_EXCLUDE names a reviewed
component, as `name` or `group:name`.

Nested components (a component's own `components`) are checked too. A bill
that is not UTF-8 JSON in the CycloneDX shape exits 2, not with a traceback.
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections.abc import Iterator
from pathlib import Path

# A POM writes the name or the URL of a licence, not its SPDX id.
ALIASES = (
    (re.compile(r"affero"), "agpl-3.0"),
    (re.compile(r"server side public"), "sspl-1.0"),
    (re.compile(r"business source"), "busl-1.1"),
    (re.compile(r"commons[ -]clause"), "commons-clause"),
    (re.compile(r"non[ -]?commercial|licenses/by-nc|\bcc[ -]by[ -]nc"), "cc-by-nc"),
)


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
    return [
        item.lower().strip()
        for item in parsed
        if isinstance(item, str) and item.strip()
    ]


def _license_text(entry: object) -> str:
    """Return the SPDX id, expression, name or URL of one `licenses` entry."""
    fields = _obj(entry, "a licenses entry")
    node = fields.get("license") or fields.get("expression") or {}
    if isinstance(node, str):
        return node
    if isinstance(node, dict):
        return str(node.get("id") or node.get("name") or node.get("url") or "")
    raise InvalidBom(f"a license is {type(node).__name__}")


def license_ids(component: dict) -> list[str]:
    """Return SPDX ids and names declared on one component."""
    entries = _seq(component.get("licenses"), "licenses")
    return [text for entry in entries if (text := _license_text(entry))]


def is_denied(license_id: str, denied: list[str]) -> bool:
    """Whether a licence id or name matches an entry of the deny list."""
    lowered = license_id.lower()
    spdx = [alias for pattern, alias in ALIASES if pattern.search(lowered)]
    return any(item in text for item in denied for text in [lowered, *spdx])


def reviewed(component: dict, skip: set[str]) -> str:
    """Return `group:name` of a component, or empty when it is excluded."""
    name = str(component.get("name") or component.get("bom-ref") or "unknown")
    group = component.get("group")
    full = f"{group}:{name}" if group else name
    return "" if {name, full} & skip else full


def denied_hits(document: dict, denied: list[str], skip: set[str]) -> list[str]:
    """Return `name: license` for each non-excluded component on the deny list."""
    return [
        f"{name}: {license_id}"
        for component in components(document)
        if (name := reviewed(component, skip))
        for license_id in license_ids(component)
        if is_denied(license_id, denied)
    ]


def unlicensed(document: dict, skip: set[str]) -> list[str]:
    """Return the non-excluded components that carry no licence."""
    return [
        name
        for component in components(document)
        if (name := reviewed(component, skip)) and not license_ids(component)
    ]


def judge(document: dict) -> list[str]:
    """Return what keeps the bill from passing."""
    if not any(True for _component in components(document)):
        return ["the bill has no component, so nothing was judged"]
    skip = excluded()
    problems = [
        f"denied license: {hit}" for hit in denied_hits(document, deny_list(), skip)
    ]
    problems += [f"no license data: {name}" for name in unlicensed(document, skip)]
    return problems


def main() -> int:
    """Return 0 when every non-excluded component has an allowed license."""
    if len(sys.argv) != 2:
        print("usage: check-cyclonedx-licenses.py <bom.json>", file=sys.stderr)
        return 2
    try:
        problems = judge(load_bom(Path(sys.argv[1]).read_bytes()))
    except InvalidBom as exc:
        print(f"error: invalid CycloneDX {sys.argv[1]}: {exc}", file=sys.stderr)
        return 2
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    if problems:
        return 1
    print("no denied licenses")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

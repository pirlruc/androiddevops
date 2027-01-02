"""Fuzz target for the CycloneDX license gate (APP-PARSE-001, SC-LIC-001).

Any input either raises InvalidBom or yields hits. The gate visits every
component, nested ones included: a breadth-first walk here must find the same
components, and each denied license among them is a hit.
"""

from __future__ import annotations

import sys
from collections import deque

from scripts_loader import fuzz, load

gate = load("check_cyclonedx_licenses", "check-cyclonedx-licenses.py")
DENIED = ["agpl-3.0", "sspl-1.0"]


def _breadth_first(document: dict) -> list[dict]:
    """Return every component object reachable through `components` arrays."""
    found: list[dict] = []
    queue = deque([document])
    while queue:
        node = queue.popleft()
        if node is not document:
            found.append(node)
        children = node.get("components")
        if isinstance(children, list):
            queue.extend(child for child in children if isinstance(child, dict))
    return found


def test_one_input(data: bytes) -> None:
    """Check one bill against the deny list and against the independent walk."""
    try:
        document = gate.load_bom(data)
        visited = list(gate.components(document))
        hits = gate.denied_hits(document, DENIED, set())
        gate.unlicensed(document, set())
        walked = _breadth_first(document)
        expected = [
            license_id
            for component in walked
            for license_id in gate.license_ids(component)
            if gate.is_denied(license_id, DENIED)
        ]
    except gate.InvalidBom:
        return
    if sorted(map(id, visited)) != sorted(map(id, walked)):
        raise AssertionError(f"gate visited {len(visited)} of {len(walked)} components")
    if len(hits) != len(expected):
        raise AssertionError(f"hits {hits} do not match denied licenses {expected}")


if __name__ == "__main__":
    fuzz(test_one_input)
    sys.exit(0)

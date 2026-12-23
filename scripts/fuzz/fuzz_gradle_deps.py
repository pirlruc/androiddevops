"""Fuzz target for the Gradle dependency report parser (APP-PARSE-001).

Any text parses into sorted, unique Maven coordinates with no empty part and
no unresolved version.
"""

from __future__ import annotations

import re
import sys

from scripts_loader import fuzz, load

sbom = load("gradle_to_cyclonedx", "gradle-to-cyclonedx.py")
PART = re.compile(r"[A-Za-z0-9_.+\-]+")


def test_one_input(data: bytes) -> None:
    """Parse one report, then check every coordinate and its package URL."""
    found = sbom.parse_dependencies(data.decode("utf-8", errors="replace"))
    keys = [(group, name) for group, name, _ in found]
    if keys != sorted(set(keys)):
        raise AssertionError(f"coordinates not sorted and unique: {keys}")
    for group, name, version in found:
        if not all(PART.fullmatch(part) for part in (group, name, version)):
            raise AssertionError(f"bad coordinate {group}:{name}:{version}")
        if version.startswith("{") or "(" in version:
            raise AssertionError(f"unresolved version {version}")
        if sbom.purl(group, name, version) != f"pkg:maven/{group}/{name}@{version}":
            raise AssertionError("package URL does not round-trip")


if __name__ == "__main__":
    fuzz(test_one_input)
    sys.exit(0)

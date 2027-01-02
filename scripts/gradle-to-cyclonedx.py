#!/usr/bin/env python3
"""CycloneDX SBOM for the runtime classpath that produced a built APK.

An Android APK stores dex, not Maven coordinates, so OSV cannot match
packages inside the archive. This reads `gradle :app:dependencies` output
and records the APK's SHA-256 on the root component (SC-SBOM-001). Each
component takes its licences from its cached POM (SC-LIC-001).
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

COORD = re.compile(r"([A-Za-z0-9_.\-]+):([A-Za-z0-9_.\-]+):([A-Za-z0-9_.+\-]+)")
MODULE = re.compile(r"([A-Za-z0-9_.\-]+):([A-Za-z0-9_.\-]+)")
VERSION = re.compile(r"[A-Za-z0-9_.+\-]+")
STRICT = re.compile(
    r"([A-Za-z0-9_.\-]+):([A-Za-z0-9_.\-]+):\{strictly\s+([A-Za-z0-9_.+\-]+)\}"
)


def _requested(payload: str) -> tuple[str, str, str] | None:
    """Return the coordinate of a line that Gradle did not replace."""
    match = STRICT.search(payload) or COORD.match(payload)
    if match is None:
        return None
    return match.group(1), match.group(2), match.group(3)


def _replaced(head: str, target: str) -> tuple[str, str, str] | None:
    """Return the coordinate after `->`: another module, or another version."""
    substitute = COORD.match(target)
    if substitute is not None:
        return substitute.group(1), substitute.group(2), substitute.group(3)
    # A dependency a BOM manages has no version before the arrow.
    module = MODULE.match(head)
    version = VERSION.match(target)
    if module is None or version is None:
        return None
    return module.group(1), module.group(2), version.group(0)


def _coordinate(payload: str) -> tuple[str, str, str] | None:
    """Return group, name, and version from one dependency line payload."""
    head, arrow, target = payload.partition("->")
    if arrow:
        return _replaced(head.strip(), target.strip())
    return _requested(payload)


def unresolved(text: str) -> list[str]:
    """Return the dependency lines that Gradle could not resolve."""
    lines = (
        line.split("---", 1)[1].strip() for line in text.splitlines() if "---" in line
    )
    return [line for line in lines if line.endswith(" FAILED")]


def parse_dependencies(text: str) -> list[tuple[str, str, str]]:
    """Parse `gradle dependencies` text into group, name, version tuples."""
    resolved: dict[tuple[str, str], str] = {}
    for line in text.splitlines():
        if "---" not in line:
            continue
        payload = line.split("---", 1)[1].strip()
        if payload.startswith("project "):
            continue
        parsed = _coordinate(payload)
        if parsed is None:
            continue
        group, name, version = parsed
        resolved[(group, name)] = version
    return sorted((group, name, version) for (group, name), version in resolved.items())


def purl(group: str, name: str, version: str) -> str:
    """Return a Maven package URL."""
    return f"pkg:maven/{group}/{name}@{version}"


def bom(apk: Path, dependencies: list[tuple[str, str, str]], licences=None) -> dict:
    """Build a CycloneDX document for an APK and its runtime coordinates."""
    digest = hashlib.sha256(apk.read_bytes()).hexdigest()
    components = []
    for group, name, version in dependencies:
        coordinate = purl(group, name, version)
        found = licences(group, name, version) if licences else []
        components.append(
            {
                "type": "library",
                "group": group,
                "name": name,
                "version": version,
                "purl": coordinate,
                "bom-ref": coordinate,
                **(
                    {"licenses": [{"license": entry} for entry in found]}
                    if found
                    else {}
                ),
            }
        )
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {
                "type": "application",
                "name": apk.name,
                "bom-ref": apk.name,
                "hashes": [{"alg": "SHA-256", "content": digest}],
            }
        },
        "components": components,
    }


def main() -> int:
    """Write a CycloneDX file. Return 2 on usage errors and 1 on missing input."""
    if len(sys.argv) != 4:
        print("usage: gradle-to-cyclonedx.py APK DEPS_TXT SBOM_JSON", file=sys.stderr)
        return 2
    apk = Path(sys.argv[1])
    deps = Path(sys.argv[2])
    out = Path(sys.argv[3])
    if not apk.is_file():
        print(f"error: APK not found: {apk}", file=sys.stderr)
        return 1
    if not deps.is_file():
        print(f"error: dependency report not found: {deps}", file=sys.stderr)
        return 1
    report = deps.read_text(encoding="utf-8", errors="replace")
    failed = unresolved(report)
    if failed:
        print(f"error: Gradle did not resolve: {', '.join(failed)}", file=sys.stderr)
        return 1
    packages = parse_dependencies(report)
    if not packages:
        print("error: no Maven coordinates in the runtime classpath", file=sys.stderr)
        return 1
    # Imported here: the fuzz build bundles only this file, and parses reports.
    from pom_licenses import licences

    out.parent.mkdir(parents=True, exist_ok=True)
    document = bom(apk, packages, licences)
    out.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(f"CycloneDX components={len(packages)} apk={apk.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

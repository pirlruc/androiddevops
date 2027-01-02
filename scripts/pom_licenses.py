#!/usr/bin/env python3
"""Licences of a Maven coordinate, read from the POM that Gradle downloaded.

`gradle dependencies` prints no licence, so the bill takes it from the POM in
the Gradle cache (or in ~/.m2), following the parent POM when a POM names none
(SC-LIC-001).
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import safe_xml

PART = re.compile(r"[A-Za-z0-9_+\-][A-Za-z0-9_.+\-]*")
MAX_PARENTS = 10


def find_pom(group: str, name: str, version: str) -> Path | None:
    """Return the cached POM of a coordinate, or None."""
    if not all(PART.fullmatch(part) for part in (group, name, version)):
        return None
    gradle = Path(os.environ.get("GRADLE_USER_HOME") or Path.home() / ".gradle")
    cached = gradle / "caches/modules-2/files-2.1" / group / name / version
    # Gradle keeps one folder for each file checksum.
    found = sorted(cached.glob("*/*.pom"))
    if found:
        return found[0]
    local = Path.home() / ".m2/repository" / Path(*group.split("."))
    pom = local / name / version / f"{name}-{version}.pom"
    return pom if pom.is_file() else None


def _declared(project: safe_xml.Element) -> list[dict[str, str]]:
    """Return the name and URL of each licence a POM declares."""
    found = []
    for block in project.findall("licenses"):
        for node in block.findall("license"):
            entry = {key: node.value(key) for key in ("name", "url")}
            entry = {key: value for key, value in entry.items() if value}
            if entry:
                found.append(entry)
    return found


def _parent(project: safe_xml.Element) -> tuple[str, str, str] | None:
    """Return the parent coordinate of a POM, or None."""
    for node in project.findall("parent"):
        return node.value("groupId"), node.value("artifactId"), node.value("version")
    return None


def licences(group: str, name: str, version: str) -> list[dict[str, str]]:
    """Return the licences of a coordinate. Empty means none is known."""
    coordinate: tuple[str, str, str] | None = (group, name, version)
    for _depth in range(MAX_PARENTS):
        if coordinate is None:
            break
        pom = find_pom(*coordinate)
        if pom is None:
            break
        try:
            project = safe_xml.parse(pom.read_bytes())
        except safe_xml.BadXml:
            break
        found = _declared(project)
        if found:
            return found
        coordinate = _parent(project)
    return []

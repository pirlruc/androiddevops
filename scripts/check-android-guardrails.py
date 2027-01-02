#!/usr/bin/env python3
"""Android manifest gates (ANDROID-SEC-002, ANDROID-SDK-001).

Each `src/main/AndroidManifest.xml` is parsed as XML. A manifest without an
`application` element, as in a library module, has nothing to set.
"""

from __future__ import annotations

import pathlib
import sys

import safe_xml

ROOT = pathlib.Path.cwd()
ANDROID = "http://schemas.android.com/apk/res/android "


def problems(path: pathlib.Path) -> list[str]:
    """Return what one manifest gets wrong."""
    try:
        manifest = safe_xml.parse(path.read_bytes())
    except safe_xml.BadXml as exc:
        return [f"ANDROID-SEC-002: {path} is not readable XML: {exc}"]
    found = []
    for application in manifest.findall("application"):
        if application.attrib.get(ANDROID + "allowBackup") != "false":
            found.append(f"ANDROID-SEC-002: {path} does not set allowBackup false")
        if application.attrib.get(ANDROID + "usesCleartextTraffic", "false") != "false":
            found.append(f"ANDROID-SDK-001: {path} allows cleartext")
    return found


def main() -> int:
    """Return 0 when manifests disable backup and cleartext."""
    manifests = sorted(ROOT.glob("**/src/main/AndroidManifest.xml"))
    if not manifests:
        print("no AndroidManifest.xml under src/main", file=sys.stderr)
        return 1
    errors = [item for path in manifests for item in problems(path)]
    if errors:
        for item in errors:
            print(item, file=sys.stderr)
        return 1
    print(f"android guardrails ok ({len(manifests)} manifests)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

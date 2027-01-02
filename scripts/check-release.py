#!/usr/bin/env python3
"""A release APK is the build of the tag that names it (REL-VER-003).

`ref TAG` fails unless TAG is a SemVer tag, annotated, at the checked-out
commit, with its own CHANGELOG.md section. `version TAG APK_DIR` fails unless
the versionName of each APK is the tag without its `v`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SEMVER = re.compile(r"v?(\d+\.\d+\.\d+(?:-[0-9A-Za-z.\-]+)?)")
VERSION_NAME = re.compile(r"^package:.*\bversionName='([^']*)'", re.MULTILINE)


class Refused(Exception):
    """The release is not what its tag says."""


def run(command: list[str]) -> str:
    """Return the output of a command that must succeed."""
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout


def aapt2() -> str:
    """Return aapt2 of the newest build-tools of the Android SDK."""
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    found = Path(sdk, "build-tools").glob("*/aapt2") if sdk else []
    tools = sorted(
        found, key=lambda path: [int(n) for n in re.findall(r"\d+", path.parent.name)]
    )
    if not tools:
        raise Refused(
            "aapt2 was not found in the build-tools of the Android SDK (CI-035)"
        )
    return str(tools[-1])


def version_of(tag: str) -> str:
    """Return the version a SemVer tag names."""
    match = SEMVER.fullmatch(tag)
    if match is None:
        raise Refused(f"'{tag}' is not a SemVer tag")
    return match.group(1)


def github(path: str) -> dict:
    """Return the `object` of a git ref or tag of the caller repository."""
    url = f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"
    return json.loads(run(["gh", "api", url]))["object"]


def check_tag(tag: str) -> None:
    """The tag is annotated and names the checked-out commit."""
    ref = github(f"git/ref/tags/{tag}")
    if ref["type"] != "tag":
        raise Refused(f"{tag} is not an annotated tag (REL-VER-003)")
    target = github(f"git/tags/{ref['sha']}")
    head = run(["git", "rev-parse", "HEAD"]).strip()
    if target["sha"] != head:
        raise Refused(f"{tag} names {target['sha']}, and the checkout is {head}")


def check_changelog(version: str, changelog: Path) -> None:
    """The changelog has a section for the version (REL-CHG-001)."""
    if not changelog.is_file():
        raise Refused(f"{changelog} is missing")
    heading = re.compile(rf"(?m)^##\s+\[v?{re.escape(version)}\]")
    if not heading.search(changelog.read_text(encoding="utf-8")):
        raise Refused(f"{changelog} has no '## [{version}]' section")


def check_versions(version: str, apk_dir: Path) -> None:
    """Each APK carries the version of the tag."""
    apks = sorted(apk_dir.glob("*.apk"))
    if not apks:
        raise Refused(f"{apk_dir} has no APK")
    tool = aapt2()
    for apk in apks:
        found = VERSION_NAME.search(run([tool, "dump", "badging", str(apk)]))
        name = found.group(1) if found else ""
        if name != version:
            raise Refused(
                f"{apk} has versionName '{name}', and the tag says '{version}'"
            )


def arguments(argv: list[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    ref = commands.add_parser("ref")
    ref.add_argument("tag")
    ref.add_argument("--changelog", type=Path, default=Path("CHANGELOG.md"))
    versions = commands.add_parser("version")
    versions.add_argument("tag")
    versions.add_argument("apk_dir", type=Path)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Return 0 when the release matches its tag."""
    options = arguments(sys.argv[1:] if argv is None else argv)
    try:
        version = version_of(options.tag)
        if options.command == "ref":
            check_tag(options.tag)
            check_changelog(version, options.changelog)
        else:
            check_versions(version, options.apk_dir)
    except Refused as exc:
        print(f"::error::{exc}")
        return 1
    except subprocess.CalledProcessError as exc:
        print(f"::error::{exc.cmd[0]} failed: {exc.stderr.strip()}")
        return 1
    print(f"release {options.command} check ok for {options.tag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Kotlin build gates used by Android callers (KT-BUILD-003, KT-BUILD-004).

Build files are read without their comments and string literals. A module that
configures the Kotlin compiler sets `allWarningsAsErrors` to a literal true,
or the root build file does so for all projects. No build file sets it to
false. A value that Gradle computes is not accepted.
"""

from __future__ import annotations

import os
import pathlib
import re
import sys

ROOT = pathlib.Path.cwd()
SKIPPED = {"build", ".gradle", ".git", "node_modules", ".androiddevops"}

NOT_CODE = re.compile(
    r'(?P<text>"""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\')'
    r"|(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)"
)
ENABLED = re.compile(r"\ballWarningsAsErrors\s*(?:=\s*true\b|\.set\(\s*true\s*\))")
DISABLED = re.compile(r"\ballWarningsAsErrors\s*(?:=\s*false\b|\.set\(\s*false\s*\))")
COMPILES = re.compile(r"\bcompilerOptions\b|\bkotlin\s*\{")
EVERY_PROJECT = re.compile(r"\b(?:allprojects|subprojects)\s*\{")
CHECKSUM = re.compile(r"(?m)^\s*distributionSha256Sum\s*[=:]\s*[0-9a-fA-F]{64}\s*$")


def code(text: str) -> str:
    """Return the source with comments and string contents blanked."""
    return NOT_CODE.sub(lambda found: '""' if found["text"] else " ", text)


def build_files() -> list[pathlib.Path]:
    """Return every build.gradle.kts outside generated folders."""
    found = []
    for folder, folders, files in os.walk(ROOT):
        folders[:] = [name for name in folders if name not in SKIPPED]
        if "build.gradle.kts" in files:
            found.append(pathlib.Path(folder) / "build.gradle.kts")
    return sorted(found)


def warning_problems(sources: dict[pathlib.Path, str]) -> list[str]:
    """Return the KT-BUILD-004 findings of the build files."""
    root = sources.get(ROOT / "build.gradle.kts", "")
    everywhere = bool(EVERY_PROJECT.search(root) and ENABLED.search(root))
    errors = []
    for path, source in sources.items():
        if DISABLED.search(source):
            errors.append(f"KT-BUILD-004: {path} sets allWarningsAsErrors to false")
        elif COMPILES.search(source) and not (everywhere or ENABLED.search(source)):
            errors.append(f"KT-BUILD-004: {path} does not set allWarningsAsErrors")
    return errors


def main() -> int:
    """Return 0 when wrapper checksum and warning policy are present."""
    errors: list[str] = []
    wrapper = ROOT / "gradle" / "wrapper" / "gradle-wrapper.properties"
    if not wrapper.is_file() or not CHECKSUM.search(
        wrapper.read_text(encoding="utf-8")
    ):
        errors.append(
            "KT-BUILD-003: gradle-wrapper.properties needs distributionSha256Sum"
        )
    sources = {path: code(path.read_text(encoding="utf-8")) for path in build_files()}
    errors += warning_problems(sources)
    if errors:
        for item in errors:
            print(item, file=sys.stderr)
        return 1
    print("kotlin guardrails ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

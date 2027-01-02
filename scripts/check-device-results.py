#!/usr/bin/env python3
"""Read the device test results of an emulator run.

Failed tests are printed with their message. With `--require`, a run with no
executed device test fails: a host JVM test on a booted emulator is not a
device test (CI-073). Result files older than the `--since` marker do not count.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import safe_xml

RESULTS = "**/build/outputs/androidTest-results/**/*.xml"
LINES = 20


def test_cases(root: Path, since: float) -> list[safe_xml.Element]:
    """Return the test cases of the result files written since the marker."""
    found: list[safe_xml.Element] = []
    for path in sorted(root.glob(RESULTS)):
        if path.stat().st_mtime < since:
            continue
        try:
            document = safe_xml.parse(path.read_bytes())
        except safe_xml.BadXml as exc:
            print(f"::warning::{path} is not readable: {exc}")
            continue
        suites = [document, *document.findall("testsuite")]
        found.extend(case for suite in suites for case in suite.findall("testcase"))
    return found


def quiet(text: str) -> str:
    """Keep test output from being read as a workflow command."""
    return text.replace("::", ": :")


def report(case: safe_xml.Element) -> list[str]:
    """Return the lines that name a failed test, or none for another one."""
    failures = case.findall("failure") + case.findall("error")
    if not failures:
        return []
    name = f"{case.attrib.get('classname', '')}.{case.attrib.get('name', '')}"
    lines = [f"FAILED {name}", failures[0].attrib.get("message", "")]
    lines += failures[0].text.strip().splitlines()[:LINES]
    return [quiet(line) for line in lines if line]


def arguments(argv: list[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path("."))
    parser.add_argument("--since", type=Path, required=True)
    parser.add_argument("--require", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Return 1 when `--require` is set and no device test ran."""
    options = arguments(sys.argv[1:] if argv is None else argv)
    cases = test_cases(options.root, options.since.stat().st_mtime)
    for case in cases:
        for line in report(case):
            print(line)
    executed = [case for case in cases if not case.findall("skipped")]
    if options.require and not executed:
        print(
            "::error::no device test ran. The script must run connected*AndroidTest "
            "(or another task that writes build/outputs/androidTest-results), "
            "or set maestro_flows"
        )
        return 1
    print(f"device tests: {len(executed)} executed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

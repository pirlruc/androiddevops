#!/usr/bin/env python3
"""Fail when mobsfscan ran without its rule engine (CI-035).

mobsfscan with ``--no-fail`` exits 0 when semgrep is missing or cannot load,
and then reports only the rules that need no engine. The JSON report lists that
in ``errors``. This script fails on any entry there, and on a report that is not
mobsfscan output.

Usage: python3 scripts/check-mobsfscan-engine.py mobsf.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def problems(report: object) -> list[str]:
    """Return one line for each reason the report cannot be trusted."""
    if not isinstance(report, dict) or "results" not in report:
        return ["not a mobsfscan JSON report: it has no results"]
    errors = report.get("errors") or []
    return [f"mobsfscan error: {str(error).strip().splitlines()[-1]}" for error in errors]


def main(argv: list[str]) -> int:
    """Check the report named on the command line."""
    if len(argv) != 2:
        print("usage: check-mobsfscan-engine.py mobsf.json", file=sys.stderr)
        return 2
    found = problems(json.loads(Path(argv[1]).read_text(encoding="utf-8")))
    if found:
        print("\n".join(found), file=sys.stderr)
        print("::error::mobsfscan did not run its semgrep rules (CI-035)", file=sys.stderr)
        return 1
    print("mobsfscan report has no engine errors")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

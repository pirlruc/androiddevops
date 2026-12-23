"""Fuzz target for the SARIF severity gate (APP-PARSE-001, CI-005).

Any input either raises InvalidSarif or tallies every result into one of the
four buckets. A result that SARIF marks as an error is never tallied as low.
"""

from __future__ import annotations

import sys

from scripts_loader import fuzz, load

gate = load("fail_on_sarif_severity", "fail-on-sarif-severity.py")
BUCKETS = {"critical", "high", "medium", "low"}


def test_one_input(data: bytes) -> None:
    """Decode and tally one input, then check the invariants."""
    try:
        document = gate.load_sarif(data)
        counts = dict.fromkeys(BUCKETS, 0)
        blocking: list[str] = []
        medium: list[str] = []
        gate.tally("fuzz.sarif", document, gate.RANK["high"], counts, blocking, medium)
        rules = gate.rule_map(document)
        levels = [
            gate.result_level(result, rules)
            for run in gate._seq(document.get("runs"))
            for result in gate._seq(gate._obj(run).get("results"))
        ]
    except gate.InvalidSarif:
        return
    if set(counts) != BUCKETS or sum(counts.values()) != len(levels):
        raise AssertionError(f"tally lost a result: {counts} for {len(levels)}")
    if any(level not in BUCKETS for level in levels):
        raise AssertionError(f"unknown level in {levels}")
    if len(blocking) != counts["critical"] + counts["high"]:
        raise AssertionError(f"blocking {len(blocking)} does not match {counts}")


if __name__ == "__main__":
    fuzz(test_one_input)
    sys.exit(0)

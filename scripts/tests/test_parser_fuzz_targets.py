"""Replay the fuzz seeds and past crash inputs through the fuzz targets.

The targets take raw bytes, so this runs without Atheris (APP-PARSE-001).
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

FUZZ = Path(__file__).resolve().parents[1] / "fuzz"
sys.path.insert(0, str(FUZZ))

TARGETS = ["fuzz_sarif", "fuzz_gradle_deps", "fuzz_cyclonedx_licenses"]

# Inputs that crashed or passed the gates before the parsers were hardened.
REGRESSIONS = [
    b"[]",
    b"\xff\xfe",
    b"[" * 100_000 + b"]" * 100_000,
    b'{"runs": 5}',
    b'{"runs": [{"results": [{"message": {"text": 5}}]}]}',
    b'{"runs": [{"results": [{"locations": ["x"]}]}]}',
    b'{"runs": [{"tool": {"driver": {"rules": [1]}}}]}',
    b'{"runs": [{"results": [{"properties": {"security-severity": 1e999}}]}]}',
    b'{"components": [{"licenses": ["AGPL-3.0"]}]}',
    b'{"components": [{"licenses": [{"license": ["AGPL-3.0"]}]}]}',
    b'{"components": [{"components": {"name": "x"}}]}',
    b"+--- a:b:{strictly 1} -> \n\\--- x:y:z (",
]


def _seeds(target: str) -> list[Path]:
    """Return the seed corpus files of one target."""
    files = sorted((FUZZ / "corpus" / target).iterdir())
    assert files, f"{target} has no seed corpus"
    return files


@pytest.mark.parametrize("target", TARGETS)
def test_seeds_hold_the_invariants(target: str) -> None:
    """Every seed passes its target's checks."""
    module = importlib.import_module(target)
    for seed in _seeds(target):
        module.test_one_input(seed.read_bytes())


@pytest.mark.parametrize("target", TARGETS)
@pytest.mark.parametrize("data", REGRESSIONS)
def test_regressions_hold_the_invariants(target: str, data: bytes) -> None:
    """A past crash input is rejected or tallied, never a traceback."""
    importlib.import_module(target).test_one_input(data)

"""Tests for check-mobsfscan-engine.py."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "check-mobsfscan-engine.py"
spec = importlib.util.spec_from_file_location("check_mobsfscan_engine", SCRIPT)
assert spec is not None and spec.loader is not None
engine = importlib.util.module_from_spec(spec)
sys.modules["check_mobsfscan_engine"] = engine
spec.loader.exec_module(engine)


def run(tmp_path: Path, report: object) -> int:
    """Write a report and return the exit code."""
    path = tmp_path / "mobsf.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    return int(engine.main(["x", str(path)]))


def test_clean_report_passes(tmp_path: Path) -> None:
    """A report with results and no errors passes."""
    assert run(tmp_path, {"results": {}, "errors": []}) == 0


def test_missing_errors_key_passes(tmp_path: Path) -> None:
    """A report without an errors key passes."""
    assert run(tmp_path, {"results": {"weak_cipher": {}}}) == 0


def test_engine_error_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A semgrep failure in errors fails the check."""
    assert run(tmp_path, {"results": {}, "errors": ["semgrep not found. Install with: pip install semgrep"]}) == 1
    assert "semgrep not found" in capsys.readouterr().err


def test_traceback_error_names_last_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A traceback is reduced to its last line."""
    error = "Traceback (most recent call last):\n  File x\nImportError: boom"
    assert run(tmp_path, {"results": {}, "errors": [error]}) == 1
    assert "ImportError: boom" in capsys.readouterr().err


@pytest.mark.parametrize("report", [[], {}, {"errors": []}, "text"])
def test_other_json_fails(tmp_path: Path, report: object) -> None:
    """Anything that is not a mobsfscan report fails."""
    assert run(tmp_path, report) == 1


def test_usage(capsys: pytest.CaptureFixture[str]) -> None:
    """Missing arguments return 2."""
    assert engine.main(["x"]) == 2
    assert "usage" in capsys.readouterr().err

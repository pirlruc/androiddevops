"""Tests for the CycloneDX license gate."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest


def _load():
    """Load the hyphenated script as a module."""
    path = Path(__file__).resolve().parents[1] / "check-cyclonedx-licenses.py"
    spec = importlib.util.spec_from_file_location("check_cyclonedx_licenses", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


main = _load().main


def _run(tmp_path: Path, payload: bytes, monkeypatch: pytest.MonkeyPatch) -> int:
    """Write a bill and invoke main with the default deny list."""
    path = tmp_path / "bom.json"
    path.write_bytes(payload)
    monkeypatch.delenv("LICENSE_DENY_LIST", raising=False)
    monkeypatch.delenv("LICENSE_GATE_EXCLUDE", raising=False)
    monkeypatch.setattr(sys, "argv", ["check-cyclonedx-licenses.py", str(path)])
    return main()


def _bill(components: list) -> bytes:
    """Return a CycloneDX bill holding the given components."""
    return json.dumps({"bomFormat": "CycloneDX", "components": components}).encode()


def test_allowed_license_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An Apache-2.0 component passes."""
    bill = _bill([{"name": "a", "licenses": [{"license": {"id": "Apache-2.0"}}]}])
    assert _run(tmp_path, bill, monkeypatch) == 0


def test_nested_denied_license_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A denied license on a nested component fails the gate."""
    inner = {"name": "inner", "licenses": [{"expression": "MIT OR AGPL-3.0"}]}
    bill = _bill([{"name": "outer", "components": [inner]}])
    assert _run(tmp_path, bill, monkeypatch) == 1


def test_excluded_component_is_skipped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """LICENSE_GATE_EXCLUDE skips a named component."""
    bill = _bill([{"name": "ok", "licenses": [{"license": {"id": "AGPL-3.0"}}]}])
    path = tmp_path / "bom.json"
    path.write_bytes(bill)
    monkeypatch.setenv("LICENSE_GATE_EXCLUDE", "ok")
    monkeypatch.setattr(sys, "argv", ["check-cyclonedx-licenses.py", str(path)])
    assert main() == 0


@pytest.mark.parametrize(
    "payload",
    [b"[1]", b"\xff", b"{", b'{"components": [{"licenses": ["AGPL-3.0"]}]}'],
)
def test_malformed_bill_exits_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, payload: bytes
) -> None:
    """A bill that is not CycloneDX JSON fails closed with 2."""
    assert _run(tmp_path, payload, monkeypatch) == 2

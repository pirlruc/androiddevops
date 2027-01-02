"""Each script refuses a wrong command line and a missing input."""

from __future__ import annotations

import runpy
import sys

import pytest
from conftest import SCRIPTS, load_script


@pytest.mark.parametrize(
    ("script", "arguments", "status"),
    [
        ("check-android-guardrails.py", [], 1),
        ("check-kotlin-guardrails.py", [], 1),
        ("check-cyclonedx-licenses.py", [], 2),
        ("gradle-to-cyclonedx.py", [], 2),
        ("check-release.py", ["ref", "latest"], 1),
        ("check-device-results.py", ["--since", "marker", "--require"], 1),
        ("check-mobsfscan-engine.py", [], 2),
    ],
)
def test_entry_point_status(tmp_path, monkeypatch, script, arguments, status) -> None:
    """The process exit status is the return value of main."""
    (tmp_path / "marker").touch()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", [script, *arguments])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(SCRIPTS / script), run_name="__main__")
    assert exit_info.value.code == status


@pytest.mark.parametrize("missing", ["apk", "deps"])
def test_a_missing_input_of_the_bill_fails(tmp_path, monkeypatch, missing) -> None:
    """The bill needs the APK and the dependency report."""
    for name in {"apk", "deps"} - {missing}:
        (tmp_path / name).write_text("+--- g:a:1\n", encoding="utf-8")
    args = [str(tmp_path / name) for name in ("apk", "deps", "out")]
    monkeypatch.setattr(sys, "argv", ["sbom", *args])
    assert load_script("gradle-to-cyclonedx.py").main() == 1


def test_a_deny_list_that_is_no_array_stops(monkeypatch) -> None:
    """A broken deny list is not an empty one."""
    monkeypatch.setenv("LICENSE_DENY_LIST", '"AGPL-3.0"')
    with pytest.raises(TypeError):
        load_script("check-cyclonedx-licenses.py").deny_list()


def test_results_older_than_the_marker_are_skipped(tmp_path) -> None:
    """A result file of an earlier run is not read."""
    folder = tmp_path / "build/outputs/androidTest-results"
    folder.mkdir(parents=True)
    (folder / "a.xml").write_text(
        "<testsuite><testcase/></testsuite>", encoding="utf-8"
    )
    module = load_script("check-device-results.py")
    assert module.test_cases(tmp_path, (folder / "a.xml").stat().st_mtime + 60) == []

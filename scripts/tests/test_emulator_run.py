"""emulator-run.sh with stand-in adb and docker (AND-BUG-02, AND-DES-03, AND-EMUREPORT-001)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
from conftest import SCRIPTS

IMAGE = "ghcr.io/pirlruc/android-maestro@sha256:" + "a" * 64
RESULTS = "app/build/outputs/androidTest-results/connected/debug"
PASSED = '<testsuite tests="1"><testcase classname="a.B" name="ok"/></testsuite>'
FAILED = (
    '<testsuite tests="1"><testcase classname="a.B" name="opens">'
    '<failure message="::error::boom">java.lang.AssertionError: boom</failure>'
    "</testcase></testsuite>"
)


def _tool(path: Path, body: str) -> None:
    """Tool."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/usr/bin/env bash\n{body}\n", encoding="utf-8")
    path.chmod(0o755)


@pytest.fixture(name="caller")
def _caller(tmp_path: Path) -> Path:
    """Caller."""
    _tool(tmp_path / "bin/adb", "echo 1")
    _tool(tmp_path / "bin/docker", 'echo "$@" >> docker.log')
    (tmp_path / "sdk/platform-tools").mkdir(parents=True)
    (tmp_path / "flows").mkdir()
    return tmp_path


def _writes(xml: str, status: int = 0) -> str:
    """Writes."""
    return f"mkdir -p {RESULTS} && echo '{xml}' > {RESULTS}/TEST-device.xml && exit {status}"


def _run(caller: Path, script: str, **env: str) -> subprocess.CompletedProcess:
    """Run."""
    base = {
        "PATH": f"{caller / 'bin'}:{os.environ['PATH']}",
        "BOOT_TIMEOUT_SECONDS": "5",
        "CALLER_SCRIPT": script,
        "ANDROID_HOME": str(caller / "sdk"),
        "RUNNER_TEMP": str(caller),
    }
    return subprocess.run(
        ["bash", str(SCRIPTS / "emulator-run.sh")],
        cwd=caller,
        env={**base, **env},
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("home", ["", "/nonexistent"])
def test_maestro_needs_platform_tools(caller: Path, home: str) -> None:
    """Maestro needs platform tools."""
    result = _run(
        caller, "true", MAESTRO_FLOWS="flows", MAESTRO_IMAGE=IMAGE, ANDROID_HOME=home
    )
    assert result.returncode == 1
    assert not (caller / "docker.log").exists()


def test_maestro_runs_with_platform_tools(caller: Path) -> None:
    """Maestro runs with platform tools."""
    result = _run(caller, "true", MAESTRO_FLOWS="flows", MAESTRO_IMAGE=IMAGE)
    assert result.returncode == 0, result.stderr
    assert "maestro test flows" in (caller / "docker.log").read_text()


def test_a_run_without_a_device_test_fails(caller: Path) -> None:
    """A run without a device test fails."""
    result = _run(caller, "echo ':app:testDebugUnitTest'")
    assert result.returncode == 1
    assert "no device test" in result.stdout


def test_results_of_an_earlier_run_do_not_count(caller: Path) -> None:
    """Results of an earlier run do not count."""
    subprocess.run(["bash", "-c", _writes(PASSED)], cwd=caller, check=False)
    old = caller / RESULTS / "TEST-device.xml"
    os.utime(old, (1, 1))
    assert _run(caller, "true").returncode == 1


def test_a_device_test_passes(caller: Path) -> None:
    """A device test passes."""
    result = _run(caller, _writes(PASSED))
    assert result.returncode == 0, result.stdout


def test_a_failed_test_is_named(caller: Path) -> None:
    """A failed test is named."""
    result = _run(caller, _writes(FAILED, 3))
    assert result.returncode == 3
    assert "a.B.opens" in result.stdout
    assert "boom" in result.stdout
    assert not [
        line
        for line in result.stdout.splitlines()
        if line.lstrip().startswith("::error::boom")
    ]
    assert "::error::boom" not in result.stdout

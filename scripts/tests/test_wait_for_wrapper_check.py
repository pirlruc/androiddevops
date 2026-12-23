"""Scorecard starts after the fixture wrapper check (KT-BUILD-003)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    ("states", "code", "message"),
    [
        (["completed success"], 0, "passed on abc"),
        (["null null", "in_progress ", "completed success"], 0, "passed on abc"),
        (["completed failure"], 1, "ended with: failure"),
        (["null null"], 1, "did not finish on abc (last state: null null)"),
    ],
)
def test_wait(tmp_path: Path, states: list[str], code: int, message: str) -> None:
    """Only a successful run ends the wait well. No run is a failure (CI-035)."""
    (tmp_path / "states").write_text("\n".join(states) + "\n", encoding="utf-8")
    gh = tmp_path / "gh"
    gh.write_text(
        "#!/bin/sh\ncd \"$(dirname \"$0\")\"\nhead -n 1 states\n"
        '[ "$(wc -l <states)" -gt 1 ] && sed -i 1d states\nexit 0\n',
        encoding="utf-8",
    )
    gh.chmod(0o755)
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/wait-for-wrapper-check.sh"), "abc"],
        env={
            "PATH": f"{tmp_path}:{os.environ['PATH']}",
            "WAIT_TRIES": "4",
            "WAIT_SECONDS": "0",
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == code, result.stdout + result.stderr
    assert message in result.stdout


def test_scorecard_job_needs_the_wait() -> None:
    """ops runs Scorecard, so it must come after the wait."""
    text = (ROOT / ".github/workflows/devops-ci.yml").read_text(encoding="utf-8")
    ops = text[text.index("\n  ops:\n") :]
    assert "    needs: wrapper-run\n" in ops[: ops.index("    uses:")]

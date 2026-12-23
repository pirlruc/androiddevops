"""The fixture wrapper check must be the workflow that Scorecard looks at."""

from __future__ import annotations

from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github/workflows"


def test_first_wrapper_workflow_runs_on_every_main_commit() -> None:
    """Scorecard reads the runs of the first file that validates a wrapper.

    A reusable workflow has no runs of its own. When one sorts first, both
    fixture jars become BinaryArtifacts alerts (KT-BUILD-003).
    """
    first = min(
        path
        for path in WORKFLOWS.glob("*.yml")
        if "gradle/actions/wrapper-validation@" in path.read_text(encoding="utf-8")
    )
    text = first.read_text(encoding="utf-8")
    assert "\non:\n  push:\n    branches: [main]\n\n" in text, first.name

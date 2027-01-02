"""Which artifacts the scan upload sends to the findings server (CI-071)."""

from __future__ import annotations

import fnmatch
import json
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"
CALLERS = ("devops-ci.yml", "security.yml")
# The default of common-scan-upload.yml, for a caller that passes no pattern.
DEFAULT_PATTERN = "common-*-results*"


def _load(name: str) -> dict:
    """Load one workflow."""
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def _pattern(name: str) -> str:
    """Pattern that the upload-scans job of a caller sends."""
    return _load(name)["jobs"]["upload-scans"]["with"].get("pattern", DEFAULT_PATTERN)


def _globs(pattern: str) -> list[str]:
    """Expand the one brace group that actions/download-artifact reads."""
    group = re.fullmatch(r"([^{}]*)\{([^{}]*)\}([^{}]*)", pattern)
    if group is None:
        return [pattern]
    head, choices, tail = group.groups()
    return [head + choice + tail for choice in choices.split(",")]


def _sent(artifact: str, pattern: str) -> bool:
    """Whether the pattern takes the artifact."""
    return any(fnmatch.fnmatchcase(artifact, glob) for glob in _globs(pattern))


def _other_artifacts() -> set[str]:
    """Every artifact name that is not a scan of this repository.

    The reusable android-*.yml workflows build the app of a caller, which in the
    caller harness is a fixture app with planted faults. The names come from the
    files, so a new artifact is judged too.
    """
    names = set()
    for path in sorted(WORKFLOWS.glob("*.yml")):
        text = path.read_text(encoding="utf-8")
        # Input defaults and the names that a call passes.
        names.update(
            re.findall(
                r"^ +(?:\w+_)?artifact(?:_name)?: ([\w.-]+)$", text, re.MULTILINE
            )
        )
        names.update(
            re.findall(
                r"^ {6}\w*artifact_name:\n(?: {8}.*\n)*? {8}default: ([\w.-]+)$",
                text,
                re.MULTILINE,
            )
        )
        # Names that a step writes, and upload steps with a name of their own,
        # without its expression suffix.
        names.update(re.findall(r'echo "artifact=([\w-]+)\$\{', text))
        for job in yaml.safe_load(text)["jobs"].values():
            for step in job.get("steps", []):
                if str(step.get("uses", "")).startswith("actions/upload-artifact@"):
                    names.add(step["with"]["name"].split("${{")[0])
    cases = (ROOT / "fixtures/harness/cases.yml").read_text(encoding="utf-8")
    names.update(re.findall(r"artifact_name: ([\w.-]+)", cases))
    names.discard("")
    # A caller that sets concurrency_suffix gets the same name with a suffix.
    return names | {f"{name}-debug" for name in names}


def test_the_artifact_names_are_read() -> None:
    """A name that the reader misses would pass the exclusion test unjudged."""
    assert _other_artifacts() >= {
        "android-debug-apk",
        "android-quality-reports",
        "android-release-apk",
        "codeql-sarif",
        "emulator-test-reports",
        "fuzz-artifacts",
        "container-image-android-maestro",
        "harness-release-fail",
        "harness-unsigned-fail",
    }


@pytest.mark.parametrize("caller", CALLERS)
def test_no_other_artifact_is_uploaded(caller: str) -> None:
    """A report of a fixture app holds planted findings, so it is never sent."""
    pattern = _pattern(caller)
    assert sorted(a for a in _other_artifacts() if _sent(a, pattern)) == []


@pytest.mark.parametrize("caller", CALLERS)
def test_the_scans_of_the_shared_jobs_are_uploaded(caller: str) -> None:
    """The scans of the shared jobs are uploaded."""
    for artifact in (
        "common-secrets-sast-results",
        "common-infra-lint-results",
        "common-supply-chain-results",
    ):
        assert _sent(artifact, _pattern(caller)), artifact


def test_the_published_image_rescans_are_uploaded() -> None:
    """Each rescan of security.yml names an artifact that the upload takes."""
    inputs = _load("security.yml")["jobs"]["security"]["with"]
    rescans = [
        scan["results_artifact"]
        for key in ("rescans", "posture_rescans")
        for scan in json.loads(inputs[key])
    ]
    assert rescans
    for artifact in rescans:
        assert _sent(artifact, _pattern("security.yml")), artifact


@pytest.mark.parametrize("caller", CALLERS)
def test_the_upload_runs_only_with_a_server(caller: str) -> None:
    """No server variable, no upload, and a pull request never uploads."""
    job = _load(caller)["jobs"]["upload-scans"]
    assert "vars.DEFECTDOJO_URL != ''" in job["if"]
    assert "/common-scan-upload.yml@" in job["uses"]
    assert job["permissions"]["id-token"] == "write"
    if "pull_request" in _load(caller).get(True):
        assert "github.event_name == 'push'" in job["if"]

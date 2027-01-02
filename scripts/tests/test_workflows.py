"""Contracts of the reusable workflows (AND-AUDIT22-001, AND-NJORD-001-T2)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"
RUNS_ON = "${{ fromJSON(inputs.runs_on || '\"ubuntu-24.04\"') }}"
RUNS_ON_TEXT = "JSON value for runs-on. Default is the hosted ubuntu-24.04 label."
GRADLE_RUNNERS = (
    "./gradlew",
    "assemble-release.sh",
    "emulator-run.sh",
    "inputs.build_command",
)


def _load(path: Path) -> dict:
    """Load."""
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _on(document: dict) -> dict:
    # YAML 1.1 reads the key `on` as true.
    """On."""
    return document.get("on", document.get(True))


def _reusables() -> list[tuple[str, dict]]:
    """Reusables."""
    found = [(p.name, _load(p)) for p in sorted(WORKFLOWS.glob("*.yml"))]
    return [(name, doc) for name, doc in found if "workflow_call" in _on(doc)]


REUSABLES = _reusables()
NAMES = [name for name, _ in REUSABLES]


def _jobs():
    """Jobs."""
    return [
        (f"{name}:{job}", doc, body)
        for name, doc in REUSABLES
        for job, body in doc["jobs"].items()
    ]


def _runs_gradle(step: dict) -> bool:
    """Runs gradle."""
    text = (
        str(step.get("run", "")) + str(step.get("with", {})) + str(step.get("env", {}))
    )
    return any(word in text for word in GRADLE_RUNNERS)


GRADLE_JOBS = [
    (key, doc, body)
    for key, doc, body in _jobs()
    if any(map(_runs_gradle, body["steps"]))
]


@pytest.mark.parametrize(("key", "doc", "job"), _jobs(), ids=[k for k, _, _ in _jobs()])
def test_every_linux_job_takes_runs_on(key: str, doc: dict, job: dict) -> None:
    """Every linux job takes runs on."""
    declared = _on(doc)["workflow_call"]["inputs"].get("runs_on", {})
    if "macos" in str(job["runs-on"]):
        return
    assert job["runs-on"] == RUNS_ON, key
    assert declared.get("type") == "string"
    assert declared.get("default") == '"ubuntu-24.04"'
    assert " ".join(declared.get("description", "").split()) == RUNS_ON_TEXT


@pytest.mark.parametrize("name", NAMES)
def test_reusable_declares_a_trigger_codeql_resolves(name: str) -> None:
    """CI-034: with workflow_call alone CodeQL treats every expression as untrusted."""
    assert "workflow_dispatch" in _on(dict(REUSABLES)[name])


@pytest.mark.parametrize(
    ("key", "doc", "job"), GRADLE_JOBS, ids=[k for k, _, _ in GRADLE_JOBS]
)
def test_wrapper_is_validated_before_gradle(key: str, doc: dict, job: dict) -> None:
    """Wrapper is validated before gradle."""
    steps = job["steps"]
    first = next(i for i, step in enumerate(steps) if _runs_gradle(step))
    before = [str(step.get("uses", "")) for step in steps[:first]]
    assert any(
        use.startswith("gradle/actions/wrapper-validation@") for use in before
    ), key


@pytest.mark.parametrize(
    ("key", "doc", "job"), GRADLE_JOBS, ids=[k for k, _, _ in GRADLE_JOBS]
)
def test_gradle_cache_key_names_the_call(key: str, doc: dict, job: dict) -> None:
    """CI-017: sibling jobs of one caller do not share a cache entry."""
    for step in job["steps"]:
        uses = str(step.get("uses", ""))
        if uses.startswith("actions/setup-java@"):
            assert "cache" not in step["with"], key
        if uses.startswith("actions/cache@") and "gradle" in str(step["with"]["path"]):
            assert "steps.gradle_cache.outputs.id" in step["with"]["key"]
    named = [s for s in job["steps"] if s.get("id") == "gradle_cache"]
    if key.startswith("android-release-apk"):
        return
    text = str(named[0]["env"]["CALL"])
    for part in ("github.workflow", "github.job", "inputs.concurrency_suffix"):
        assert part in text, key


def test_vcpkg_cache_sees_module_manifests() -> None:
    """Vcpkg cache sees module manifests."""
    text = (WORKFLOWS / "android-gradle-ci.yml").read_text(encoding="utf-8")
    assert "hashFiles('**/vcpkg.json', '**/vcpkg-configuration.json')" in text


@pytest.mark.parametrize(
    ("name", "job", "step", "variable"),
    [
        ("android-gradle-ci.yml", "gradle", "Gradle", "GRADLE_TASKS"),
        ("android-jvm-fuzz.yml", "fuzz", "Run the fuzz tests", "GRADLE_ARGS"),
    ],
)
def test_gradle_arguments_are_not_globbed(
    tmp_path: Path, name, job, step, variable
) -> None:
    """Gradle arguments are not globbed."""
    steps = dict(REUSABLES)[name]["jobs"][job]["steps"]
    script = next(s["run"] for s in steps if s.get("name") == step)
    gradlew = tmp_path / "gradlew"
    gradlew.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > args\n', encoding="utf-8")
    gradlew.chmod(0o755)
    (tmp_path / "Evil.FuzzTest").touch()
    env = {"PATH": "/usr/bin:/bin", variable: "test --tests *.FuzzTest"}
    subprocess.run(["bash", "-c", script], cwd=tmp_path, env=env, check=True)
    assert (tmp_path / "args").read_text().split("\n")[1:4] == [
        "test",
        "--tests",
        "*.FuzzTest",
    ]


def test_emulator_pulls_a_private_maestro_image() -> None:
    """Emulator pulls a private maestro image."""
    document = dict(REUSABLES)["android-emulator.yml"]
    job = document["jobs"]["connected"]
    assert job["permissions"].get("packages") == "read"
    assert "packages_token" in _on(document)["workflow_call"]["secrets"]
    assert any("docker login ghcr.io" in str(s.get("run", "")) for s in job["steps"])


def test_emulator_gpu_mode_is_an_input() -> None:
    """Emulator gpu mode is an input."""
    document = dict(REUSABLES)["android-emulator.yml"]
    assert (
        _on(document)["workflow_call"]["inputs"]["gpu_mode"]["default"]
        == "swiftshader_indirect"
    )
    runners = [
        s
        for s in document["jobs"]["connected"]["steps"]
        if "android-emulator-runner" in str(s.get("uses"))
    ]
    assert runners and all(
        "-gpu ${{ inputs.gpu_mode }}" in s["with"]["emulator-options"] for s in runners
    )


def test_release_apk_checks_the_tag() -> None:
    """Release apk checks the tag."""
    document = dict(REUSABLES)["android-release-apk.yml"]
    inputs = _on(document)["workflow_call"]["inputs"]
    assert {
        "release_tag",
        "allow_untagged",
        "changelog",
        "license_gate_exclude",
    } <= set(inputs)
    text = (WORKFLOWS / "android-release-apk.yml").read_text(encoding="utf-8")
    assert "check-release.py ref" in text and "check-release.py version" in text
    assert text.index("check-release.py ref") < text.index("assemble-release.sh")


@pytest.mark.parametrize("path", sorted(WORKFLOWS.glob("*.yml")), ids=lambda p: p.name)
def test_top_level_permissions_are_empty(path: Path) -> None:
    """CI-025: default deny, and each job names what it needs."""
    assert _load(path)["permissions"] == {}


def test_python_default_is_the_org_version() -> None:
    """PY-RUN-003."""
    document = dict(REUSABLES)["android-mobsf.yml"]
    assert (
        _on(document)["workflow_call"]["inputs"]["python_version"]["default"] == "3.13"
    )


def test_emulator_report_name_holds_no_slash(tmp_path: Path) -> None:
    """A suffix that is a path still gives a valid artifact name (CI-058)."""
    steps = dict(REUSABLES)["android-emulator.yml"]["jobs"]["connected"]["steps"]
    script = next(s["run"] for s in steps if s.get("name") == "Name the test reports")
    output = tmp_path / "output"
    for suffix, name in (("", ""), ("app/debug", "-app-debug")):
        output.write_text("", encoding="utf-8")
        env = {"PATH": "/usr/bin:/bin", "GITHUB_OUTPUT": str(output), "SUFFIX": suffix}
        subprocess.run(["bash", "-c", script], env=env, check=True)
        written = output.read_text(encoding="utf-8")
        assert written == f"artifact=emulator-test-reports{name}\n"


def test_release_apk_without_a_tag_input_builds_the_run_commit() -> None:
    """An empty release_tag names the tag of a tag run, else github.sha (CI-034)."""
    steps = dict(REUSABLES)["android-release-apk.yml"]["jobs"]["release-apk"]["steps"]
    ref = steps[0]["with"]["ref"]
    assert ref.endswith("|| github.ref_type == 'tag' && github.ref || github.sha }}")

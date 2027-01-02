"""The signing and signature scripts of android-release-apk (KT-BUILD-003, CI-035)."""

from __future__ import annotations

import base64
import hashlib
import os
import subprocess
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
WORKFLOWS = SCRIPTS.parent / ".github/workflows"
CERTIFICATE = b"release certificate"
DIGEST = hashlib.sha256(CERTIFICATE).hexdigest()
SIGNING = {
    "KEYSTORE_BASE64": base64.b64encode(b"keystore").decode(),
    "KEYSTORE_PASSWORD": "store",
    "KEY_ALIAS": "release",
    "KEY_PASSWORD": "key",
}


def _tool(path: Path, body: str) -> None:
    """Tool."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/usr/bin/env bash\n{body}\n", encoding="utf-8")
    path.chmod(0o755)


def _run(cwd: Path, script: str, *args: str, **env: str) -> subprocess.CompletedProcess:
    """Run."""
    return subprocess.run(
        ["bash", str(SCRIPTS / script), *args],
        cwd=cwd,
        env={"PATH": f"{cwd / 'bin'}:{os.environ['PATH']}", **env},
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture(name="project")
def _project(tmp_path: Path) -> Path:
    """A project whose Gradle keeps a copy of the properties it reads."""
    _tool(
        tmp_path / "gradlew",
        "cp gradle.properties seen.properties 2>/dev/null\nexit ${GRADLE_EXIT:-0}",
    )
    _tool(
        tmp_path / "bin/keytool",
        f"printf '{CERTIFICATE.decode()}'\nexit ${{KEYTOOL_EXIT:-0}}",
    )
    return tmp_path


def _assemble(project: Path, **env: str) -> subprocess.CompletedProcess:
    """Assemble."""
    return _run(
        project,
        "assemble-release.sh",
        GRADLE_TASK=":app:assembleRelease",
        GITHUB_OUTPUT=str(project / "output"),
        RUNNER_TEMP=str(project),
        **env,
    )


@pytest.mark.parametrize("original", ["a=1\nb=last", "a=1\nb=last\n"])
def test_last_property_survives(project: Path, original: str) -> None:
    """A file without a final newline keeps its last value, and is restored."""
    props = project / "gradle.properties"
    props.write_text(original, encoding="utf-8")
    result = _assemble(project, **SIGNING)
    assert result.returncode == 0, result.stdout + result.stderr
    seen = (project / "seen.properties").read_text(encoding="utf-8").splitlines()
    assert seen[:2] == ["a=1", "b=last"]
    assert "android.injected.signing.key.alias=release" in seen
    assert props.read_text(encoding="utf-8") == original
    assert (project / "output").read_text(encoding="utf-8") == f"certificate={DIGEST}\n"
    assert not list(project.glob("release-signing.*"))


def test_no_properties_file_is_left(project: Path) -> None:
    """Without a gradle.properties the signing file is removed, also on failure."""
    assert _assemble(project, GRADLE_EXIT="3", **SIGNING).returncode == 3
    assert (project / "seen.properties").is_file()
    assert not (project / "gradle.properties").exists()
    assert not list(project.glob("release-signing.*"))


@pytest.mark.parametrize(
    ("env", "message"),
    [
        ({}, "keystore secrets are empty"),
        ({**SIGNING, "KEY_ALIAS": ""}, "alias or a password is empty"),
        ({**SIGNING, "KEY_PASSWORD": "a#b"}, "contains a newline, hash"),
        ({**SIGNING, "KEY_PASSWORD": "a\\b"}, "contains a newline, hash"),
        ({**SIGNING, "KEY_ALIAS": "a\nb"}, "contains a newline, hash"),
        ({**SIGNING, "KEYSTORE_BASE64": "%%%"}, "is not base64"),
        ({**SIGNING, "KEYTOOL_EXIT": "1"}, "does not open"),
    ],
)
def test_bad_signing_input_fails(
    project: Path, env: dict[str, str], message: str
) -> None:
    """Gradle does not run with a missing or wrong signing value."""
    result = _assemble(project, **env)
    assert result.returncode == 1
    assert message in result.stdout
    assert not (project / "seen.properties").exists()


def test_unsigned_build_names_no_certificate(project: Path) -> None:
    """allow_unsigned builds without a keystore and reports no certificate."""
    assert _assemble(project, ALLOW_UNSIGNED="true").returncode == 0
    assert (project / "output").read_text(encoding="utf-8") == "certificate=\n"


def _verify(
    tmp_path: Path, signer: str | None, *args: str
) -> subprocess.CompletedProcess:
    """Verify."""
    if signer is not None:
        _tool(tmp_path / "sdk/build-tools/36.0.0/apksigner", signer)
    return _run(
        tmp_path,
        "verify-release-apk.sh",
        "apk",
        *args,
        ANDROID_HOME=str(tmp_path / "sdk"),
    )


def _digest_line(digest: str) -> str:
    """Digest line."""
    return f"echo 'Signer #1 certificate SHA-256 digest: {digest}'"


def test_release_signature_passes(tmp_path: Path) -> None:
    """An APK signed with the release key passes, whatever its file name is."""
    (tmp_path / "apk").mkdir()
    (tmp_path / "apk/mobile-release.apk").touch()
    result = _verify(tmp_path, _digest_line(DIGEST), DIGEST)
    assert (result.returncode, result.stdout) == (0, "apk=apk/mobile-release.apk\n")


@pytest.mark.parametrize(
    ("signer", "message"),
    [
        ("echo 'DOES NOT VERIFY'; exit 1", "has no valid signature"),
        (_digest_line("0" * 64), "is not signed with the release key"),
        (None, "apksigner was not found"),
    ],
)
def test_wrong_signature_fails(
    tmp_path: Path, signer: str | None, message: str
) -> None:
    """An unsigned APK, another key, and a missing apksigner fail (CI-035)."""
    (tmp_path / "apk").mkdir()
    (tmp_path / "apk/app-release.apk").touch()
    result = _verify(tmp_path, signer, DIGEST)
    assert result.returncode == 1
    assert message in result.stderr


@pytest.mark.parametrize(
    "second", ["0" * 64, None], ids=["another-signer", "same-signer"]
)
def test_every_signer_is_the_release_key(tmp_path: Path, second: str | None) -> None:
    """One matching line does not pass an APK with a second certificate."""
    (tmp_path / "apk").mkdir()
    (tmp_path / "apk/app-release.apk").touch()
    other = second or DIGEST
    signer = (
        f"{_digest_line(DIGEST)}\necho 'Signer #2 certificate SHA-256 digest: {other}'"
    )
    assert _verify(tmp_path, signer, DIGEST).returncode == (1 if second else 0)


@pytest.mark.parametrize(
    ("stamp", "status"),
    [("0" * 64, 0), (None, 0)],
    ids=["source-stamp", "plain"],
)
def test_build_tools_37_lines_are_read(tmp_path: Path, stamp, status: int) -> None:
    """apksigner 37 writes `V2 Signer:`; the source stamp is not a signer."""
    (tmp_path / "apk").mkdir()
    (tmp_path / "apk/app-release.apk").touch()
    signer = f"echo 'V2 Signer: certificate SHA-256 digest: {DIGEST}'"
    if stamp:
        signer += f"\necho 'Source Stamp Signer certificate SHA-256 digest: {stamp}'"
    assert _verify(tmp_path, signer, DIGEST).returncode == status


def test_a_password_with_leading_space_fails(project: Path) -> None:
    """Java properties strip the space, so the password would change."""
    result = _assemble(project, **{**SIGNING, "KEY_PASSWORD": " key"})
    assert result.returncode == 1
    assert not (project / "seen.properties").exists()


@pytest.mark.parametrize("existing", [True, False])
def test_secrets_are_never_in_a_readable_file(project: Path, existing: bool) -> None:
    """The properties file with the passwords is 0600 while Gradle reads it."""
    props = project / "gradle.properties"
    if existing:
        props.write_text("a=1\n", encoding="utf-8")
        props.chmod(0o644)
    _tool(project / "gradlew", "stat -c %a gradle.properties > mode")
    assert _assemble(project, **SIGNING).returncode == 0
    assert (project / "mode").read_text() == "600\n"
    if existing:
        assert oct(props.stat().st_mode & 0o777) == "0o644"
    else:
        assert not props.exists()


@pytest.mark.parametrize("create", [True, False])
def test_missing_apk_fails(tmp_path: Path, create: bool) -> None:
    """A wrong apk_dir fails, also for an unsigned build."""
    if create:
        (tmp_path / "apk").mkdir()
    result = _verify(tmp_path, None)
    assert result.returncode == 1
    assert "set apk_dir" in result.stderr


@pytest.mark.parametrize("name", ["android-apk-sbom", "android-release-apk"])
def test_wrapper_is_validated_before_gradle(name: str) -> None:
    """The wrapper check comes before each step that runs the caller's wrapper."""
    text = (WORKFLOWS / f"{name}.yml").read_text(encoding="utf-8")
    steps = text[text.index("    steps:") :]
    check = steps.index("uses: gradle/actions/wrapper-validation@")
    runs = [steps.find(word) for word in ("./gradlew", "assemble-release.sh")]
    assert all(run == -1 or check < run for run in runs)
    assert max(runs) > check

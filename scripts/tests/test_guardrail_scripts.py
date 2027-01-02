"""The Android and Kotlin gates parse files, they do not match substrings (AND-BUG-03)."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import load_script

android = load_script("check-android-guardrails.py")
kotlin = load_script("check-kotlin-guardrails.py")

NS = 'xmlns:android="http://schemas.android.com/apk/res/android"'


def _write(path: Path, text: str) -> None:
    """Write."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _android(tmp_path: Path, monkeypatch, *manifests: str) -> int:
    """Android."""
    for index, body in enumerate(manifests):
        _write(tmp_path / f"m{index}/src/main/AndroidManifest.xml", body)
    monkeypatch.setattr(android, "ROOT", tmp_path)
    return android.main()


def _app(attributes: str, extra: str = "") -> str:
    """App."""
    return f"<manifest {NS}>{extra}<application {attributes}/></manifest>"


SAFE = 'android:allowBackup="false"'


@pytest.mark.parametrize(
    "manifest",
    [
        _app("", "<!-- " + SAFE + " -->"),
        _app(SAFE + " android:usesCleartextTraffic = 'true'"),
        _app("android:allowBackup='true'", "<!-- " + SAFE + " -->"),
        "<manifest",
        f'<!DOCTYPE x [<!ENTITY a "b">]><manifest {NS}/>',
    ],
)
def test_bad_manifest_fails(tmp_path, monkeypatch, manifest) -> None:
    """A comment, another quoting, broken XML and an entity do not pass."""
    assert _android(tmp_path, monkeypatch, manifest) == 1


def test_library_manifest_needs_no_application(tmp_path, monkeypatch) -> None:
    """A library module has no application element."""
    library = f"<manifest {NS}/>"
    assert _android(tmp_path, monkeypatch, _app(SAFE), library) == 0


def test_other_quoting_passes(tmp_path, monkeypatch) -> None:
    """Single quotes and spaces are the same XML."""
    assert _android(tmp_path, monkeypatch, _app("android:allowBackup = 'false'")) == 0


def _kotlin(
    tmp_path: Path, monkeypatch, files: dict[str, str], wrapper: str = ""
) -> int:
    """Kotlin."""
    checksum = wrapper or "distributionSha256Sum=" + "a" * 64
    _write(tmp_path / "gradle/wrapper/gradle-wrapper.properties", checksum + "\n")
    for name, body in files.items():
        _write(tmp_path / name, body)
    monkeypatch.setattr(kotlin, "ROOT", tmp_path)
    return kotlin.main()


def _module(line: str) -> str:
    """Module."""
    return "kotlin {\n  compilerOptions {\n    " + line + "\n  }\n}\n"


@pytest.mark.parametrize(
    "line",
    [
        "allWarningsAsErrors.set(false)",
        "allWarningsAsErrors = false",
        "// allWarningsAsErrors = true",
        "/* allWarningsAsErrors.set(true) */",
        'val s = "allWarningsAsErrors = true"',
    ],
)
def test_warnings_not_errors_fails(tmp_path, monkeypatch, line) -> None:
    """Only a literal true in code turns the gate on."""
    assert _kotlin(tmp_path, monkeypatch, {"app/build.gradle.kts": _module(line)}) == 1


def test_nested_module_is_checked(tmp_path, monkeypatch) -> None:
    """A module two folders down is a module."""
    files = {
        "app/build.gradle.kts": _module("allWarningsAsErrors = true"),
        "core/network/build.gradle.kts": _module("jvmTarget.set(x)"),
    }
    assert _kotlin(tmp_path, monkeypatch, files) == 1


@pytest.mark.parametrize(
    "line", ["allWarningsAsErrors = true", "allWarningsAsErrors.set( true )"]
)
def test_warnings_as_errors_passes(tmp_path, monkeypatch, line) -> None:
    """Both DSL forms pass."""
    assert _kotlin(tmp_path, monkeypatch, {"a/b/build.gradle.kts": _module(line)}) == 0


def test_root_setting_covers_every_module(tmp_path, monkeypatch) -> None:
    """A subprojects block in the root build file covers the modules."""
    files = {
        "build.gradle.kts": "subprojects {\n  x { allWarningsAsErrors.set(true) }\n}\n",
        "app/build.gradle.kts": _module("jvmTarget.set(x)"),
    }
    assert _kotlin(tmp_path, monkeypatch, files) == 0


def test_commented_wrapper_checksum_fails(tmp_path, monkeypatch) -> None:
    """A commented property is no checksum."""
    wrapper = "# distributionSha256Sum=" + "a" * 64
    assert _kotlin(tmp_path, monkeypatch, {}, wrapper) == 1


def test_no_manifest_fails(tmp_path, monkeypatch) -> None:
    """No manifest fails."""
    assert _android(tmp_path, monkeypatch) == 1

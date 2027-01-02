"""The release is the tag that it names (AND-BUG-07, REL-VER-003)."""

from __future__ import annotations

import json

import pytest
from conftest import SCRIPTS, load_script

HEAD = "a" * 40


@pytest.fixture(name="release")
def _release():
    """Release."""
    assert (SCRIPTS / "check-release.py").is_file(), "check-release.py is missing"
    return load_script("check-release.py")


def _calls(release, monkeypatch, ref_type="tag", commit=HEAD, badging=None):
    """Calls."""
    answers = {
        "repos/o/r/git/ref/tags/1.2.0": {"object": {"type": ref_type, "sha": "t"}},
        "repos/o/r/git/tags/t": {"object": {"type": "commit", "sha": commit}},
        "repos/o/r/git/ref/tags/v1.2.0": {"object": {"type": ref_type, "sha": "t"}},
    }

    def run(command: list[str]) -> str:
        if command[0] == "gh":
            return json.dumps(answers[command[-1]])
        if command[0] == "git":
            return HEAD + "\n"
        return badging or "package: name='x' versionCode='1' versionName='1.2.0'\n"

    monkeypatch.setattr(release, "run", run)
    monkeypatch.setattr(release, "aapt2", lambda: "aapt2")
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")


def _changelog(tmp_path, text="## [1.2.0] - 2027-01-02\n"):
    """Changelog."""
    path = tmp_path / "CHANGELOG.md"
    path.write_text(text, encoding="utf-8")
    return str(path)


@pytest.mark.parametrize("tag", ["1.2.0", "v1.2.0"])
def test_annotated_tag_with_changelog_passes(release, monkeypatch, tmp_path, tag):
    """Annotated tag with changelog passes."""
    _calls(release, monkeypatch)
    assert release.main(["ref", tag, "--changelog", _changelog(tmp_path)]) == 0


@pytest.mark.parametrize(
    ("tag", "kwargs", "changelog"),
    [
        ("latest", {}, "## [latest]\n"),
        ("1.2.0", {"ref_type": "commit"}, "## [1.2.0]\n"),
        ("1.2.0", {"commit": "b" * 40}, "## [1.2.0]\n"),
        ("1.2.0", {}, "## [Unreleased]\n- 1.2.0\n## [1.1.0]\n"),
    ],
    ids=["not-semver", "lightweight", "other-commit", "no-section"],
)
def test_wrong_ref_fails(release, monkeypatch, tmp_path, tag, kwargs, changelog):
    """Wrong ref fails."""
    _calls(release, monkeypatch, **kwargs)
    path = _changelog(tmp_path, changelog)
    assert release.main(["ref", tag, "--changelog", path]) == 1


def test_missing_changelog_fails(release, monkeypatch, tmp_path):
    """Missing changelog fails."""
    _calls(release, monkeypatch)
    assert release.main(["ref", "1.2.0", "--changelog", str(tmp_path / "no")]) == 1


@pytest.mark.parametrize(
    ("badging", "status"),
    [
        (None, 0),
        ("package: name='x' versionName='1.1.0'\n", 1),
        ("no package line\n", 1),
    ],
)
def test_version_name_is_the_tag(release, monkeypatch, tmp_path, badging, status):
    """Version name is the tag."""
    _calls(release, monkeypatch, badging=badging)
    (tmp_path / "app.apk").touch()
    assert release.main(["version", "v1.2.0", str(tmp_path)]) == status


def test_no_apk_fails(release, monkeypatch, tmp_path):
    """No apk fails."""
    _calls(release, monkeypatch)
    assert release.main(["version", "1.2.0", str(tmp_path)]) == 1


def test_failing_command_is_a_refusal(release, monkeypatch, tmp_path, capsys):
    """Failing command is a refusal."""
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")

    def run(command):
        raise release.subprocess.CalledProcessError(1, command, stderr="Not Found")

    monkeypatch.setattr(release, "run", run)
    assert release.main(["ref", "1.2.0", "--changelog", _changelog(tmp_path)]) == 1
    assert "gh failed: Not Found" in capsys.readouterr().out


def test_newest_build_tools_wins(release, monkeypatch, tmp_path):
    """Newest build tools wins."""
    for version in ("9.0.0", "36.0.0"):
        (tmp_path / "build-tools" / version).mkdir(parents=True)
        (tmp_path / "build-tools" / version / "aapt2").touch()
    monkeypatch.setenv("ANDROID_HOME", str(tmp_path))
    assert release.aapt2() == str(tmp_path / "build-tools/36.0.0/aapt2")
    monkeypatch.delenv("ANDROID_HOME")
    monkeypatch.delenv("ANDROID_SDK_ROOT", raising=False)
    with pytest.raises(release.Refused):
        release.aapt2()


def test_run_returns_the_output(release):
    """Run returns the output."""
    assert release.run(["echo", "x"]) == "x\n"

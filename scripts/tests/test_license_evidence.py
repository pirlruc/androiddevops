"""The licence gate judges real licence data (AND-BUG-01, SC-LIC-001, SC-VULN-001)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from conftest import load_script

gate = load_script("check-cyclonedx-licenses.py")
sbom = load_script("gradle-to-cyclonedx.py")


def _gate(tmp_path: Path, monkeypatch, components: list, exclude: str = "") -> int:
    """Gate."""
    path = tmp_path / "bom.json"
    path.write_text(json.dumps({"components": components}), encoding="utf-8")
    monkeypatch.delenv("LICENSE_DENY_LIST", raising=False)
    monkeypatch.setenv("LICENSE_GATE_EXCLUDE", exclude)
    monkeypatch.setattr(sys, "argv", ["gate", str(path)])
    return gate.main()


def test_zero_components_fail(tmp_path: Path, monkeypatch) -> None:
    """A scan over zero packages is not a pass (CI-073)."""
    assert _gate(tmp_path, monkeypatch, []) == 1


def test_component_without_a_licence_fails(tmp_path: Path, monkeypatch, capsys) -> None:
    """A component with no licence data is not a pass."""
    assert _gate(tmp_path, monkeypatch, [{"group": "g", "name": "a"}]) == 1
    assert "g:a" in capsys.readouterr().err


@pytest.mark.parametrize("exclude", ["a", "g:a"])
def test_excluded_component_needs_no_licence(tmp_path, monkeypatch, exclude) -> None:
    """LICENSE_GATE_EXCLUDE takes a name or group:name."""
    licensed = {"name": "b", "licenses": [{"license": {"id": "MIT"}}]}
    parts = [{"group": "g", "name": "a"}, licensed]
    assert _gate(tmp_path, monkeypatch, parts, exclude) == 0


@pytest.mark.parametrize(
    "name",
    [
        "GNU Affero General Public License v3.0",
        "Server Side Public License, v 1",
        "Business Source License 1.1",
        "Creative Commons Attribution-NonCommercial 4.0",
        "Apache 2.0 with Commons Clause",
    ],
)
def test_pom_licence_names_match_the_deny_list(tmp_path, monkeypatch, name) -> None:
    """A POM writes a licence name, not an SPDX id."""
    part = {"name": "a", "licenses": [{"license": {"name": name}}]}
    assert _gate(tmp_path, monkeypatch, [part]) == 1


def _pom(cache: Path, coordinate: str, body: str) -> None:
    """Pom."""
    group, name, version = coordinate.split(":")
    folder = cache / "caches/modules-2/files-2.1" / group / name / version / "0abc"
    folder.mkdir(parents=True)
    (folder / f"{name}-{version}.pom").write_text(
        f'<project xmlns="http://maven.apache.org/POM/4.0.0">{body}</project>',
        encoding="utf-8",
    )


def _licence(name: str) -> str:
    """Licence."""
    return f"<licenses><license><name>{name}</name></license></licenses>"


def _bill(tmp_path: Path, monkeypatch, report: str) -> list[dict]:
    """Bill."""
    (tmp_path / "app.apk").write_bytes(b"apk")
    (tmp_path / "deps.txt").write_text(report, encoding="utf-8")
    monkeypatch.setenv("GRADLE_USER_HOME", str(tmp_path / "gradle"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    args = [str(tmp_path / n) for n in ("app.apk", "deps.txt", "out.json")]
    monkeypatch.setattr(sys, "argv", ["sbom", *args])
    assert sbom.main() == 0
    return json.loads((tmp_path / "out.json").read_text())["components"]


def test_licences_come_from_the_pom_and_its_parent(tmp_path, monkeypatch) -> None:
    """A component carries the licences of its POM, or of the parent POM."""
    cache = tmp_path / "gradle"
    _pom(cache, "g:direct:1", _licence("Apache-2.0"))
    parent = "<parent><groupId>g</groupId><artifactId>top</artifactId><version>2</version></parent>"
    _pom(cache, "g:child:1", parent)
    _pom(cache, "g:top:2", _licence("MIT"))
    parts = _bill(tmp_path, monkeypatch, "+--- g:direct:1\n\\--- g:child:1\n")
    found = {p["name"]: [e["license"]["name"] for e in p["licenses"]] for p in parts}
    assert found == {"direct": ["Apache-2.0"], "child": ["MIT"]}


def test_a_bom_managed_dependency_is_in_the_bill() -> None:
    """A line without a version before the arrow is a dependency too."""
    report = "+--- g:managed -> 1.5\n\\--- g:old:1 -> other.group:new:2 (*)\n"
    assert sbom.parse_dependencies(report) == [
        ("g", "managed", "1.5"),
        ("other.group", "new", "2"),
    ]


def test_an_unresolved_dependency_fails(tmp_path, monkeypatch) -> None:
    """A FAILED line means the report is not the classpath."""
    (tmp_path / "app.apk").write_bytes(b"apk")
    (tmp_path / "deps.txt").write_text("+--- g:a:1\n\\--- g:b:1 FAILED\n")
    args = [str(tmp_path / n) for n in ("app.apk", "deps.txt", "out.json")]
    monkeypatch.setattr(sys, "argv", ["sbom", *args])
    assert sbom.main() == 1


pom = load_script("pom_licenses.py")


@pytest.mark.parametrize(
    "body",
    [
        "<licenses>",
        '<!DOCTYPE x [<!ENTITY a "b">]><project/>',
        "<project><licenses><license/></licenses></project>",
        (
            "<project><parent><groupId>..</groupId><artifactId>a</artifactId>"
            "<version>1</version></parent></project>"
        ),
    ],
    ids=["broken", "entity", "empty-licence", "parent-outside-the-cache"],
)
def test_a_pom_without_usable_licence_gives_none(tmp_path, monkeypatch, body) -> None:
    """A pom without usable licence gives none."""
    folder = tmp_path / "caches/modules-2/files-2.1/g/a/1/0abc"
    folder.mkdir(parents=True)
    (folder / "a-1.pom").write_text(body, encoding="utf-8")
    monkeypatch.setenv("GRADLE_USER_HOME", str(tmp_path))
    assert pom.licences("g", "a", "1") == []


def test_the_local_maven_repository_is_read(tmp_path, monkeypatch) -> None:
    """The local maven repository is read."""
    folder = tmp_path / ".m2/repository/g/h/a/1"
    folder.mkdir(parents=True)
    body = "<licenses><license><url>https://x/mit</url></license></licenses>"
    (folder / "a-1.pom").write_text(f"<project>{body}</project>", encoding="utf-8")
    monkeypatch.delenv("GRADLE_USER_HOME", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert pom.licences("g.h", "a", "1") == [{"url": "https://x/mit"}]
    assert pom.licences("g.h", "a", "2") == []
    assert pom.licences("g/h", "a", "1") == []


def test_a_parent_cycle_ends(tmp_path, monkeypatch) -> None:
    """A parent cycle ends."""
    parent = "<parent><groupId>g</groupId><artifactId>a</artifactId><version>1</version></parent>"
    _pom(tmp_path, "g:a:1", parent)
    monkeypatch.setenv("GRADLE_USER_HOME", str(tmp_path))
    assert pom.licences("g", "a", "1") == []


def test_a_licence_node_of_another_type_is_invalid(tmp_path, monkeypatch) -> None:
    """A licence node of another type is invalid."""
    assert (
        _gate(tmp_path, monkeypatch, [{"name": "a", "licenses": [{"license": 3}]}]) == 2
    )

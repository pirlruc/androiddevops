"""The device test report (AND-EMUREPORT-001)."""

from __future__ import annotations

from conftest import load_script

results = load_script("check-device-results.py")

FOLDER = "app/build/outputs/androidTest-results/connected/debug"


def _main(tmp_path, xml: str, *options: str) -> int:
    """Main."""
    marker = tmp_path / "marker"
    marker.touch()
    folder = tmp_path / FOLDER
    folder.mkdir(parents=True)
    (folder / "TEST-a.xml").write_text(xml, encoding="utf-8")
    return results.main([str(tmp_path), "--since", str(marker), *options])


def test_a_suite_of_suites_is_read(tmp_path, capsys) -> None:
    """A suite of suites is read."""
    xml = (
        '<testsuites><testsuite><testcase classname="c" name="t">'
        '<error message="broke">trace</error></testcase></testsuite></testsuites>'
    )
    assert _main(tmp_path, xml, "--require") == 0
    assert "FAILED c.t\nbroke\ntrace" in capsys.readouterr().out


def test_skipped_tests_are_no_evidence(tmp_path) -> None:
    """Skipped tests are no evidence."""
    xml = '<testsuite><testcase name="t"><skipped/></testcase></testsuite>'
    assert _main(tmp_path, xml, "--require") == 1


def test_an_unreadable_result_is_named(tmp_path, capsys) -> None:
    """An unreadable result is named."""
    assert _main(tmp_path, "<testsuite", "--require") == 1
    assert "not readable" in capsys.readouterr().out

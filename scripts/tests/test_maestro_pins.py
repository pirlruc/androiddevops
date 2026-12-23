"""Every default Maestro image is the README pin (CI-062)."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIGEST = re.compile(r"ghcr\.io/pirlruc/android-maestro@(sha256:[0-9a-f]{64})")
# The maestro_image input block, up to the next input at the same indent.
INPUT = re.compile(r"^      maestro_image:\n((?:        .*\n)+)", re.MULTILINE)


def test_emulator_default_is_the_readme_pin() -> None:
    """The maestro_image default and every README pin name one digest."""
    workflow = (ROOT / ".github/workflows/android-emulator.yml").read_text(
        encoding="utf-8"
    )
    block = INPUT.search(workflow)
    assert block is not None, "android-emulator.yml has no maestro_image input"
    default = re.search(r"^        default:\s*(\S+)\s*$", block.group(1), re.MULTILINE)
    assert default is not None, "maestro_image has no default"
    match = DIGEST.fullmatch(default.group(1))
    assert match is not None, (
        f"maestro_image default is not a digest pin: {default.group(1)}"
    )
    readme = set(DIGEST.findall((ROOT / "README.md").read_text(encoding="utf-8")))
    assert readme == {match.group(1)}, (
        f"README pins {readme}, the default is {match.group(1)}"
    )


def test_run_maestro_default_is_the_readme_pin() -> None:
    """The local runner starts the image that the README names."""
    script = (ROOT / "scripts/run-maestro.sh").read_text(encoding="utf-8")
    readme = set(DIGEST.findall((ROOT / "README.md").read_text(encoding="utf-8")))
    assert set(DIGEST.findall(script)) == readme

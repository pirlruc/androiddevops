"""Load a hyphenated script from scripts/ as a module for a fuzz target.

A PyInstaller bundle (the ClusterFuzzLite build) unpacks the script next to
the target under sys._MEIPASS. A checkout loads it from the parent folder.
"""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType


def load(name: str, filename: str) -> ModuleType:
    """Return scripts/<filename> loaded as module <name>."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    spec = importlib.util.spec_from_file_location(name, base / filename)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {filename} from {base}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def fuzz(test_one_input: Callable[[bytes], None]) -> None:
    """Run test_one_input under Atheris with every loaded module instrumented."""
    import atheris

    atheris.instrument_all()
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()

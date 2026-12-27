"""Load the board scripts the way they run: next to their own platform.py.

rv901t/*.py `import platform`, meaning rv901t/platform.py (Python puts the
script's directory first on sys.path). The tests load that file under the
name "platform" only while a script is imported, then put the standard
library module back.
"""
import importlib.util
import sys
from pathlib import Path

import pytest
from litex.soc.integration.builder import Builder

ROOT = Path(__file__).resolve().parent.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rv901t_platform = load("rv901t_platform", ROOT / "rv901t" / "platform.py")


def load_design(path):
    stdlib_platform = sys.modules.get("platform")
    sys.modules["platform"] = rv901t_platform
    try:
        return load(path.parent.name + "_" + path.stem, path)
    finally:
        if stdlib_platform is not None:
            sys.modules["platform"] = stdlib_platform


def generate(soc, output_dir):
    """Write the design's Verilog and constraints without running a vendor toolchain."""
    builder = Builder(soc, output_dir=str(output_dir), compile_software=False, compile_gateware=False)
    builder.build(run=False)
    return output_dir / "gateware"


@pytest.fixture
def gateware_only(monkeypatch, tmp_path):
    """Make a design's main() build into tmp_path without the FPGA toolchain."""

    class NoToolchainBuilder(Builder):
        def __init__(self, soc, output_dir):
            super().__init__(soc, output_dir=output_dir, compile_software=False, compile_gateware=False)

        def build(self, **kwargs):
            return super().build(run=False, **kwargs)

    monkeypatch.chdir(tmp_path)
    return NoToolchainBuilder

"""5a-75b/pin-scan/gen_lpf.py: LPF constraints and a ROM of pad names for the pin scanner."""
import runpy
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "5a-75b" / "pin-scan" / "gen_lpf.py"
PINOUT = SCRIPT.parent / "ECP5U25Pinout.csv"


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    (tmp_path / "pinout.csv").write_bytes(PINOUT.read_bytes())
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def run(monkeypatch):
    def run_script(*argv):
        monkeypatch.setattr(sys, "argv", ["gen_lpf.py", *argv])
        return runpy.run_path(str(SCRIPT), run_name="__main__")

    return run_script


@pytest.mark.parametrize("package", ["CABGA381", "CABGA256"])
def test_every_usable_io_gets_a_pad_and_a_rom_entry(workdir, run, package):
    run("pinout.csv", "top.lpf", "name.hex", "--package", package)
    lpf = (workdir / "top.lpf").read_text().splitlines()
    rom = (workdir / "name.hex").read_bytes().splitlines()
    assert len(lpf) == 2 * len(rom)
    assert len(rom) > 100
    first_site = lpf[0].split('SITE "')[1].split('"')[0]
    assert lpf[0].startswith('LOCATE COMP "pads[0]" SITE "')
    assert lpf[1] == 'IOBUF PORT "pads[0]" PULLMODE=UP;'
    assert rom[0] == (first_site.encode().hex().encode() + b"00")[:6]
    assert all("PROGRAMN" not in line for line in lpf)
    names = [line.split("# ")[1] for line in lpf[::2]]
    assert all(name[:2] in ("PT", "PB", "PL", "PR") for name in names)


def test_each_package_uses_its_own_ball_column(workdir, run):
    run("pinout.csv", "big.lpf", "big.hex", "--package", "CABGA381")
    run("pinout.csv", "small.lpf", "small.hex", "--package", "CABGA256")
    big = (workdir / "big.lpf").read_text().splitlines()
    small = (workdir / "small.lpf").read_text().splitlines()
    assert big[0].split("# ")[1] == small[0].split("# ")[1]
    assert big != small


@pytest.mark.parametrize("paths", [("../pinout.csv", "a.lpf", "a.hex"), ("pinout.csv", "../a.lpf", "a.hex"), ("pinout.csv", "a.lpf", ".")])
def test_paths_must_stay_inside_the_working_directory(workdir, run, paths):
    argv = (*paths, "--package", "CABGA381")
    with pytest.raises(ValueError, match="escapes base directory"):
        run(*argv)


def test_unknown_package_is_rejected(workdir, run):
    with pytest.raises(SystemExit):
        run("pinout.csv", "a.lpf", "a.hex", "--package", "QFN48")

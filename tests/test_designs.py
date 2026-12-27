"""The RGMII and SDRAM test designs elaborate and generate gateware (no FPGA toolchain)."""
import pytest
from litex_boards.platforms import colorlight_5a_75b

from conftest import ROOT, generate, load_design, rv901t_platform

rv901t_rgmii = load_design(ROOT / "rv901t" / "rgmii_test.py")
rv901t_sdram = load_design(ROOT / "rv901t" / "sdram_test.py")
colorlight_rgmii = load_design(ROOT / "5a-75b" / "rgmii_test.py")


@pytest.mark.parametrize(("phy", "rx_pin"), [(0, "F1"), (1, "K3")])
def test_rv901t_rgmii_uses_the_chosen_phy(tmp_path, phy, rx_pin):
    soc = rv901t_rgmii.RGMIITest(rv901t_platform.Platform(), eth_phy=phy, ip_address="10.0.0.2")
    gateware = generate(soc, tmp_path)
    ucf = next(gateware.glob("*.ucf")).read_text()
    assert f'LOC={rx_pin}' in ucf
    assert 'LOC=M9' in ucf
    verilog = next(gateware.glob("*.v")).read_text()
    assert "PLL_ADV" in verilog
    assert soc.sys_clk_freq == int(133e6)


def test_rv901t_sdram_test_has_the_bist_and_the_sdram_pins(tmp_path):
    soc = rv901t_sdram.SDRAMTest(rv901t_platform.Platform())
    gateware = generate(soc, tmp_path)
    assert soc.sys_clk_freq == int(75e6)
    assert hasattr(soc, "sdram_generator")
    assert hasattr(soc, "sdram_checker")
    verilog = next(gateware.glob("*.v")).read_text()
    assert "ODDR2" in verilog
    assert "VexRiscv" in verilog
    ucf = next(gateware.glob("*.ucf")).read_text()
    assert "LOC=K11" in ucf


def test_m12l64322a_geometry():
    module = rv901t_sdram.M12L64322A(int(75e6), "1:1")
    assert (module.nbanks, module.nrows, module.ncols) == (4, 2048, 256)
    assert module.memtype == "SDR"


def test_colorlight_rgmii_on_the_v7_board(tmp_path):
    soc = colorlight_rgmii.RGMIITest(colorlight_5a_75b.Platform(revision="7.0"), eth_phy=1)
    gateware = generate(soc, tmp_path)
    verilog = next(gateware.glob("*.v")).read_text()
    assert "EHXPLLL" in verilog
    assert any(gateware.glob("*.lpf"))


@pytest.mark.parametrize(
    ("design", "suffix"),
    [(rv901t_rgmii, ".ucf"), (rv901t_sdram, ".ucf"), (colorlight_rgmii, ".lpf")],
)
def test_main_builds_into_build(gateware_only, monkeypatch, tmp_path, design, suffix):
    monkeypatch.setattr(design, "Builder", gateware_only)
    design.main()
    assert any((tmp_path / "build" / "gateware").glob("*" + suffix))

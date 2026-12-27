"""rv901t/platform.py: the RV901T's FPGA, pins, connectors and HUB75E hat."""
import pytest
from litex.build.xilinx import XilinxPlatform

from conftest import rv901t_platform


@pytest.fixture
def board():
    return rv901t_platform.Platform()


def pins(platform, name, number=0):
    for resource in platform.constraint_manager.available:
        if resource[0] == name and resource[1] == number:
            return resource
    raise KeyError((name, number))


def test_spartan6_part_and_25mhz_clock(board):
    assert isinstance(board, XilinxPlatform)
    assert board.device == "xc6slx16-2-ftg256"
    assert board.default_clk_name == "clk25"
    assert board.default_clk_period == pytest.approx(40.0)


@pytest.mark.parametrize(
    ("name", "number", "width"),
    [("clk25", 0, 1), ("user_led", 0, 1), ("bufdir", 0, 1), ("sdram_clock", 0, 1), ("sdram_clock", 1, 1)],
)
def test_single_pins_can_be_requested(board, name, number, width):
    assert len(board.request(name, number)) == width


def test_two_rgmii_phys_and_the_sdram_bus(board):
    for phy in (0, 1):
        eth = board.request("eth", phy)
        assert len(eth.rx_data) == 4
        assert len(eth.tx_data) == 4
        clocks = board.request("eth_clocks", phy)
        assert len(clocks.tx) == len(clocks.rx) == 1
    sdram = board.request("sdram")
    assert (len(sdram.a), len(sdram.dq), len(sdram.ba)) == (11, 32, 2)
    serial = board.request("serial")
    assert len(serial.tx) == len(serial.rx) == 1


def test_clock_pin_and_io_standard(board):
    name, number, *constraints = pins(board, "clk25")
    assert (name, number) == ("clk25", 0)
    assert [c.identifiers for c in constraints if hasattr(c, "identifiers")] == [["M9"]]
    assert any(getattr(c, "name", None) == "LVCMOS33" for c in constraints)


def test_connectors_map_header_pins_to_fpga_balls(board):
    connectors = board.constraint_manager.connector_manager.connector_table
    assert set(connectors) == {"J600", "J601"}
    assert connectors["J600"][4] == "J6"
    assert connectors["J600"][6] == "A11"


def test_hub75e_hat_resolves_through_the_connectors(board):
    board.add_extension(rv901t_platform.hub75e)
    control = board.request("hub75_control")
    assert len(control.bank) == 5
    chains = [board.request("hub75_chain", i) for i in range(len([r for r in rv901t_platform.hub75e if r[0] == "hub75_chain"]))]
    assert all(len(chain.r) == len(chain.g) == len(chain.b) == 2 for chain in chains)
    bank_pins = next(r for r in rv901t_platform.hub75e if r[0] == "hub75_control")
    resolved = board.constraint_manager.connector_manager.resolve_identifiers(
        bank_pins[2].constraints[0].identifiers
    )
    connectors = board.constraint_manager.connector_manager.connector_table
    assert resolved == [connectors["J601"][n] for n in (42, 41, 40, 39)] + ["A11"]

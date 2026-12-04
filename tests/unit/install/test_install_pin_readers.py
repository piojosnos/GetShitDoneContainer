# --------------------------------------------------------------------------------
# Tests that the three versions.env readers agree
# --------------------------------------------------------------------------------
# The host build, the selfcheck and the installer each read versions.env; one reader
# replaces the three later, until then this test keeps them in step.
# --------------------------------------------------------------------------------

from install_helpers import REPO_DIR
from pins import parse_versions_text
from sbx.build import read_pins as read_build_pins
from sbx_install.pins import read_pins as read_installer_pins


# --------------------------------------------------------------------------------

def test_the_three_pin_readers_read_the_same_pins():
    versions_file = REPO_DIR / "versions.env"
    build_pin_map = read_build_pins(versions_file)
    selfcheck_pin_map = parse_versions_text(versions_file.read_text(encoding="utf-8"))
    installer_pin_map = read_installer_pins(versions_file)

    assert build_pin_map
    assert selfcheck_pin_map == build_pin_map
    assert installer_pin_map == build_pin_map

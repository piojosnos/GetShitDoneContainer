# --------------------------------------------------------------------------------
# Tests of read_pins, the one reader of versions.env
# --------------------------------------------------------------------------------
# Each test writes its own small versions file in a temp directory.
# --------------------------------------------------------------------------------

from pathlib import Path

import pytest

from sbx_core.cli import SbxError
from sbx_core.pins import read_pins


def test_read_pins_returns_the_pairs_in_file_order_and_skips_every_other_line(tmp_path):
    versions1 = tmp_path / "versions1.env"
    versions1.write_text(
        "# comment1\nPIN2=value2\n\nPIN1=a=b\n  PIN3 = value3\npin4=value4\n",
        encoding="utf-8",
    )

    pin_map = read_pins(versions1)

    assert list(pin_map.items()) == [("PIN2", "value2"), ("PIN1", "a=b")]


# --------------------------------------------------------------------------------

def test_read_pins_keeps_a_command_substitution_as_text_and_runs_nothing(tmp_path):
    versions_file = tmp_path / "versions.env"
    versions_file.write_text("NODE_VERSION=$(touch pwned)\nOTHER_VERSION=`touch pwned2`\n", encoding="utf-8")

    pin_map = read_pins(versions_file)

    assert pin_map == {"NODE_VERSION": "$(touch pwned)", "OTHER_VERSION": "`touch pwned2`"}
    assert not (tmp_path / "pwned").exists()
    assert not (Path.cwd() / "pwned").exists()


# --------------------------------------------------------------------------------

def test_an_unreadable_file_is_a_refusal_that_names_it(tmp_path):
    missing1 = tmp_path / "missing1.env"

    with pytest.raises(SbxError) as error1:
        read_pins(missing1)

    assert str(error1.value) == f"cannot read {missing1}"

import pytest

from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins

PLUGINS = load_plugins()
TUPLE58 = load_keyboards()["tuple58"]
DESIGNS = {build: resolve(TUPLE58, build, PLUGINS) for build in TUPLE58.builds}


def test_it_has_58_keys():
    assert 2 * len(TUPLE58.keys) == 58


def test_the_matrix_is_full():
    used = {(k.row, k.col) for k in TUPLE58.keys} | {TUPLE58.bays["inner"].button}
    rows, cols = PLUGINS[TUPLE58.matrix].provides.matrix
    assert rows * cols == len(used)


def test_the_builds_and_their_firmware():
    assert {build: d.firmware for build, d in DESIGNS.items()} == {"wired": "qmk", "wired-rgb": "qmk", "wireless": "zmk"}


def test_the_knob_is_on_the_lhs_and_the_trackpad_on_the_rhs():
    for design in DESIGNS.values():
        assert "knob-ec11" in [p.id for p in design.halves["lhs"].plugins]
        assert "trackpad-tps43" in [p.id for p in design.halves["rhs"].plugins]


def test_every_build_has_the_same_board():
    wired, *others = (d.board for d in DESIGNS.values())
    assert all(board == wired for board in others)
    fitted = {place for d in DESIGNS.values() for half in d.halves.values() for place in half.parts}
    assert set(wired) == fitted


def test_only_the_rgb_build_fits_leds_and_only_the_wireless_one_a_battery():
    fitted = {build: set(d.halves["lhs"].parts) for build, d in DESIGNS.items()}
    assert {b for b, places in fitted.items() if "key-leds" in places} == {"wired-rgb"}
    assert {b for b, places in fitted.items() if "battery-socket" in places} == {"wireless"}
    assert {b for b, places in fitted.items() if "link-jack" in places} == {"wired", "wired-rgb"}


def test_the_solder_jumpers_to_close():
    closed = {build: {side: [name for name, is_closed in half.jumpers.items() if is_closed]
                      for side, half in d.halves.items()} for build, d in DESIGNS.items()}
    wired, wireless = {"lhs": ["5V"], "rhs": ["5V", "RHS"]}, {"lhs": ["COL5"], "rhs": ["COL5"]}
    assert closed == {"wired": wired, "wired-rgb": wired, "wireless": wireless}


def test_the_controller_is_behind_the_bay():
    bay, controller = TUPLE58.bays["inner"].box, TUPLE58.controller
    assert controller.y0 >= bay.y1
    assert controller.x0 + controller.x1 == pytest.approx(bay.x0 + bay.x1)

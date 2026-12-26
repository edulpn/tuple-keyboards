"""The firmware's source files, and that the check against the half board finds a wrong one."""
import re
from functools import cache

import pytest

from tuple_kb.build import firmware
from tuple_kb.build.firmware import common, keycodes
from tuple_kb.core.firmware import Layer
from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.verify.firmware import compare

BUILDS = ("wired", "wired-rgb", "wireless")
KEYS, KNOB, LINK, HAND = ("every key is on its switch's row and column", "each knob is on its encoder's contacts", "the halves can talk",
                          "each half knows its side")
I2C = "I2C is on the module's lines"
NFC, WAKES = "the NFC pins are ordinary ones", "any key wakes a sleeping half"


@cache
def design(build):
    return resolve(load_keyboards()["tuple58"], build, load_plugins())


def failed(build, change=lambda name, text: text):
    d = design(build)
    files = {name: change(name, text) for name, text in firmware.SOURCES[d.firmware](d).items()}
    return {check.what for check in compare(d, files) if not check.ok}


def swapped(end, old, new):
    def change(name, text):
        if not name.endswith(end):
            return text
        assert old in text
        return text.replace(old, "\0").replace(new, old).replace("\0", new)
    return change


@pytest.mark.parametrize("build", BUILDS)
def test_it_matches_the_half_board(build):
    assert failed(build) == set()


@pytest.mark.parametrize("build, end, old, new, found", [
    ("wired", "keyboard.json", '"GP20"', '"GP9"', {KEYS}),
    ("wired", "keyboard.json", '"GP29"', '"GP26"', {KEYS}),
    ("wired", "keyboard.json", "COL2ROW", "ROW2COL", {KEYS}),
    ("wired", "keyboard.json", '"GP28"', '"GP27"', {KNOB}),
    ("wired", "keyboard.json", '"pin_a": "NO_PIN"', '"pin_a": "GP28"', {KNOB}),
    ("wired", "config.h", "GP0", "GP1", {LINK}),
    ("wired", "config.h", "115200", "230400", {LINK}),
    ("wired", "config.h", "GP3", "GP5", {I2C}),
    ("wired", "/wired.c", "GP16", "GP17", {HAND}),
    ("wired", "/wired.c", "input_high(GP16)", "input(GP16)", {HAND}),
    ("wireless", "_rhs.overlay", "&gpio1 11 ", "&gpio1 6 ", {KEYS}),
    ("wireless", "_rhs.overlay", "col-offset = <6>", "col-offset = <5>", {KEYS}),
    ("wireless", "tuple58.dtsi", "RC(0,0)", "RC(0,1)", {KEYS}),
    ("wireless", "_lhs.overlay", "a-gpios", "b-gpios", {KNOB}),
    ("wireless", "tuple58.dtsi", "nfct-pins-as-gpios;", "", {NFC}),
    ("wireless", "tuple58.dtsi", "wakeup-source;", "", {WAKES}),
])
def test_what_does_not_match_is_found(build, end, old, new, found):
    change = swapped(end, old, new) if new else lambda name, text: text.replace(old, "") if name.endswith(end) else text
    assert failed(build, change) == found


def test_every_key_of_the_keymap_exists_and_is_there_once():
    d = design("wireless")
    known = [layer.name for layer in d.keyboard.layers]
    for layer in d.keyboard.layers:
        for name in common.names(d, layer):
            assert name.startswith("@") or name in keycodes.NAMES
    base = [name for name in common.names(d, d.keyboard.layers[0]) if name not in ("___", "xxx")]
    assert len(base) == len(set(base)) == len(common.positions(d))
    with pytest.raises(ValueError, match="no key is called 'Any'"):
        keycodes.qmk("Any", known, rgb=False)
    with pytest.raises(ValueError, match="no layer 'games'"):
        keycodes.zmk("@games", known)
    with pytest.raises(ValueError, match="has 2 keys"):
        common.names(d, Layer("short", "A B"))


def test_the_trackpad_is_reset_and_turned_on_the_rhs():
    wired, wireless = (firmware.SOURCES[design(b).firmware](design(b)) for b in ("wired", "wireless"))
    folder = "keyboards/tuple58/wired"
    assert "#define POINTING_DEVICE_RIGHT\n" in wired[f"{folder}/config.h"] and "IQS5XX_ROTATION_180" in wired[f"{folder}/config.h"]
    assert re.search(r"if \(!is_keyboard_left_impl\(\)\) \{\s+gpio_set_pin_output\(GP27\);", wired[f"{folder}/wired.c"])
    lhs, rhs = (wireless[f"boards/shields/tuple58/tuple58_{side}.overlay"] for side in ("lhs", "rhs"))
    assert "flip-x;" in rhs and "flip-y;" in rhs and "azoteq" not in lhs and "&listener_rhs" in lhs


def test_no_pin_is_left_to_fill_in():
    for build in BUILDS:
        for name, text in firmware.SOURCES[design(build).firmware](design(build)).items():
            assert "$" not in text.replace("$(shields_list_contains", ""), name

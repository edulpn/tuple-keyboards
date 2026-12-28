"""What Tuple58 has to come out as, written out."""
from collections import Counter

import pytest

from tuple_kb.core import values
from tuple_kb.core.resolver import resolve
from tuple_kb.core.schematic import MODULE_KEY
from tuple_kb.core.signals import Jumper
from tuple_kb.registry import load_keyboards, load_plugins

PLUGINS = load_plugins()
TUPLE58 = load_keyboards()["tuple58"]
DESIGNS = {build: resolve(TUPLE58, build, PLUGINS) for build in TUPLE58.builds}


def test_it_has_58_keys_a_pitch_apart():
    assert 2 * len(TUPLE58.keys) == 58
    assert {d.pitch for d in DESIGNS.values()} == {(19.05, 19.05)}


def test_the_matrix_is_full():
    used = {(k.row, k.col) for k in TUPLE58.keys} | {MODULE_KEY}
    assert {d.matrix for d in DESIGNS.values()} == {(5, 6)}
    assert used == {(row, col) for row in range(5) for col in range(6)}


def test_the_builds_their_controllers_and_firmware():
    assert {build: (d.controller.id, d.firmware) for build, d in DESIGNS.items()} == {
        f"{build}{end}": by for end in ("", "-trackball")
        for build, by in {"wired": ("rp2040-ce", "qmk"), "wired-rgb": ("rp2040-ce", "qmk"), "wireless": ("nice-nano", "zmk")}.items()}


def test_the_parts_fitted_on_each_half():
    always = {"key-switches": "mx-hotswap-socket", "key-diodes": "1n4148w", "reset-button": "button-6mm",
              "module-connector": "port-fpc-22", "module-fuse": "smd1206p050tf"}
    cable = {"controller": "rp2040-ce", "link-jack": "usb-c-jack", "link-fuse": "mf-msmf075",
             "link-surge-tx": "pesd5v0u1ba", "link-surge-rx": "pesd5v0u1ba",
             "link-resistor-tx": "resistor-680", "link-resistor-rx": "resistor-680",
             "link-capacitor-tx": "capacitor-560p", "link-capacitor-rx": "capacitor-560p"}
    leds = {"key-leds": "sk6812-mini-e", "led-capacitors": "capacitor-100n", "led-buffer": "sn74lv1t34",
            "led-resistor": "resistor-330", "led-buffer-capacitor": "capacitor-100n"}
    builds = {"wired": cable, "wired-rgb": cable | leds,
              "wireless": {"controller": "nice-nano-v2", "battery-socket": "jst-ph-2", "battery-switch": "slide-switch"}}
    fitted = {(build, side): {place: part.id for place, part in half.parts.items()}
              for build, d in DESIGNS.items() for side, half in d.halves.items()}
    assert fitted == {(build, side): always | builds[build.removesuffix("-trackball")] for build in DESIGNS for side in ("lhs", "rhs")}


def test_the_knob_is_on_the_lhs_and_the_pointer_on_the_rhs():
    for build, d in DESIGNS.items():
        assert {side: {bay: m.id for bay, m in half.modules.items()} for side, half in d.halves.items()} == {
            "lhs": {"inner": "knob-ec11"}, "rhs": {"inner": "trackball-34" if build.endswith("trackball") else "trackpad-tps43"}}


def test_the_currents():
    drawn = {build: {side: {rail: round(use.used_ma) for rail, use in half.rails.items()} for side, half in d.halves.items()}
             for build, d in DESIGNS.items()}
    for build in ("wired", "wired-rgb", "wireless"):            # the trackball counts as much as the trackpad
        assert drawn.pop(f"{build}-trackball") == drawn[build]
    assert drawn == {"wired": {"lhs": {"3V3": 30, "5V": 0}, "rhs": {"3V3": 35, "5V": 0}},
                     "wired-rgb": {"lhs": {"3V3": 30, "5V": 111}, "rhs": {"3V3": 35, "5V": 111}},
                     "wireless": {"lhs": {"3V3": 20, "RAW": 0}, "rhs": {"3V3": 25, "RAW": 0}}}
    # a cable adds the halves up; without one each charges by itself, at 100 mA
    assert {build: round(d.usb.used_ma) for build, d in DESIGNS.items() if not build.endswith("trackball")} == {
        "wired": 65, "wired-rgb": 287, "wireless": 125}
    assert {(use.limit_ma, d.usb.limit_ma) for d in DESIGNS.values() for half in d.halves.values()
            for rail, use in half.rails.items() if rail == "3V3"} == {(200, 500)}


def test_the_solder_jumpers_to_close():
    closed = {build: {side: {jumper for jumper, is_closed in half.jumpers.items() if is_closed}
                      for side, half in d.halves.items()} for build, d in DESIGNS.items()}
    wired = {"lhs": {Jumper.FIVE_VOLTS}, "rhs": {Jumper.FIVE_VOLTS, Jumper.RHS}}
    wireless = {"lhs": {Jumper.COL5}, "rhs": {Jumper.COL5}}
    assert closed == {build: wireless if build.startswith("wireless") else wired for build in DESIGNS}


def test_the_controller_is_behind_the_bay():
    bay, controller = TUPLE58.bays["inner"].box, TUPLE58.controller
    assert controller.y0 >= bay.y1
    assert controller.x0 + controller.x1 == pytest.approx(bay.x0 + bay.x1)


def test_the_printed_values_are_the_ones_the_simulations_use():
    printed = {text.text for text in TUPLE58.texts}
    assert {f"{values.LINK_OHMS:.0f}", f"{values.LINK_CAPACITOR * 1e12:.0f}p", f"{values.LED_DATA_OHMS:.0f}"} <= printed


def test_the_faces_differ_only_in_their_language_and_in_which_side_they_are():
    front, back = (Counter(text.text for text in TUPLE58.texts if text.face == face) for face in "FB")
    assert set(front - back) == {"typealias Keyboard =", "(lhs: Half, rhs: Half)",
                                 "lhs → switches on this side", "rhs → sockets on this side"}
    assert set(back - front) == {"fun keyboard(lhs: Half, rhs: Half)", "= lhs to rhs",
                                 "rhs → switches on this side", "lhs → sockets on this side"}

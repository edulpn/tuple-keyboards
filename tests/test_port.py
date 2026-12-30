"""The module port: its order on each board, what a cable the wrong way round does, and the modules it has room for."""
from dataclasses import replace
from pathlib import Path

import pytest

from tuple_kb.build import half_board, module_board
from tuple_kb.core.firmware import BUTTON, Contact
from tuple_kb.core.footprints import PORT_ORDER
from tuple_kb.core.plugin import Kind, Needs, Plugin
from tuple_kb.core.resolver import ResolveError, resolve
from tuple_kb.core.signals import Jumper
from tuple_kb.core.signals import Signal as S
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.verify.board import modules, port

PLUGINS = load_plugins()
TUPLE58 = load_keyboards()["tuple58"]
MODULES = {name: plugin for name, plugin in PLUGINS.items() if plugin.carrier}
IN_THE_OPENING = ("trackball-34", "dial-as5600", "switches-4")          # so their connectors are on top
BUILDS = ("wired", "wired-rgb", "wireless")
PULLED, REVERSED = "port: pull-ups for I2C, if it uses that", "port: a reversed cable joins no supply to anything else"
FUSED = "port: RAW goes through a fuse before the cable"
BOTH = {f"port: the connector's contacts on face {face}" for face in "FB"}


# ---------------------------------------------------------------- the boards
def half():
    return half_board.lay_out(resolve(TUPLE58, "wired", PLUGINS))


def connector(board):
    return next(part for part in board.parts if part.ref in ("connector", "module-connector"))


def faults(board, **changes):
    plug = replace(connector(board), **changes)
    asked = port.half(board, plug) if board.name == "tuple58" else port.module(board, plug, i2c="SDA" in plug.nets)
    return {found.what for found in asked if not found.ok}


@pytest.mark.parametrize("name", MODULES)
def test_a_modules_board_keeps_to_it(name):
    board = module_board.lay_out(MODULES[name])
    order = f"port: the connector's contacts on face {'F' if name in IN_THE_OPENING else 'B'}"
    plug = connector(board)
    turned = replace(plug.footprint, pads=tuple(replace(pad, at=(-pad.at[0], pad.at[1])) for pad in plug.footprint.pads))
    other_way = replace(plug.footprint, pads=tuple(replace(pad, at=(pad.at[0], -pad.at[1])) for pad in plug.footprint.pads))
    assert faults(board) == set()
    assert faults(board, footprint=turned) == {order}
    assert faults(board, footprint=other_way) == {order}
    one, other = [*(name for name in plug.nets if name in {*S.__members__} - {"SDA", "SCL"}), "GND"][:2]
    assert faults(board, nets={**plug.nets, one: plug.nets[other]}) == {order}


def test_the_half_board_keeps_to_it():
    board = half()
    nets = connector(board).nets
    assert faults(board) == set()
    assert faults(board, nets={name: net for name, net in nets.items() if name != "CS"}) == BOTH
    assert faults(board, nets={**nets, "SDA": nets["SCL"], "SCL": nets["SDA"]}) == BOTH


def test_a_supply_that_a_reversed_cable_joins_to_a_signal_is_found():
    board = half()
    nets = connector(board).nets
    assert faults(board, nets={**nets, "RAW": nets["GND"], "GND": nets["RAW"]}) == {*BOTH, FUSED}   # still a supply on itself
    assert faults(board, nets={**nets, "GPIO1": "GND"}) == {*BOTH, REVERSED}


def test_a_supply_without_its_fuse_is_found():
    board = half()
    assert faults(board, nets={**connector(board).nets, "RAW": "RAW"}) == {FUSED}


def test_a_cable_that_is_a_contact_off_joins_the_unregulated_supply_to_no_signal():
    beside = {PORT_ORDER[i + step] for i, name in enumerate(PORT_ORDER) if name == "RAW" for step in (-1, 1)}
    assert beside == {"RAW", "GND"}


def test_i2c_without_pull_ups_is_found():
    board = module_board.lay_out(MODULES["trackpad-tps43"])
    assert faults(replace(board, parts=tuple(part for part in board.parts if part.ref != "pull-up-sda"))) == {PULLED}


def test_the_lines_of_i2c_need_no_pull_ups_as_plain_ones():
    board = module_board.lay_out(MODULES["trackpad-tps43"])
    bare = replace(board, parts=tuple(part for part in board.parts if not part.ref.startswith("pull-up")))
    assert all(check.ok for check in port.module(bare, connector(bare), i2c=False))


@pytest.mark.parametrize("module", ["knob-ec11", "trackpad-tps43"])
def test_the_cable_is_long_enough_and_a_connector_further_out_is_found(module):
    lengths = [check for check in modules.checks(resolve(TUPLE58, "wired", PLUGINS)) if check.what.startswith(f"{module}: port: the 50 mm")]
    assert [check.ok for check in lengths] == [True]
    assert port.cable(-17.3, 11.4, 3.9).ok and not port.cable(-17.3, 14.0, 3.9).ok


# ---------------------------------------------------------------- modules to come, each on every build
I2C, SPI, PAIR = (S.SDA, S.SCL), (S.SCLK, S.MOSI, S.MISO, S.MODULE_CS), (S.GPIO1, S.GPIO2)
SAYS = (S.MISO, S.MODULE_CS)                    # which module it is, on one without a sensor that is asked
LIGHTS = {"RAW": 40.0}
TO_COME = {                                     # the signals beside the keys', and the lines of these
    "a trackpad with two buttons": (Needs(signals=(*I2C, *PAIR)), (S.SCLK, S.MOSI)),
    "a trackball with lights": (Needs(signals=(*SPI, *PAIR, S.LED_DATA), current_ma=LIGHTS), ()),
    "a pointing stick with three buttons": (Needs(signals=(*I2C, S.GPIO1)), (S.GPIO2, S.SCLK, S.MOSI)),
    "a macro pad with lights": (Needs(signals=(*SAYS, S.LED_DATA), current_ma=LIGHTS), (*PAIR, S.SCLK, S.MOSI)),
    "a macro pad with a screen": (Needs(signals=(*SAYS, *I2C), current_ma={"3V3": 20.0}, i2c=(0x3C,)), (*PAIR, S.SCLK, S.MOSI)),
    "a knob with two keys and a screen": (Needs(signals=(*SAYS, *PAIR, *I2C), current_ma={"3V3": 25.0}, i2c=(0x3C,)), (S.SCLK, S.MOSI)),
    "a touch screen": (Needs(signals=(*SPI, *PAIR, *I2C), current_ma={"3V3": 120.0}), ()),
    "a joystick with two keys": (Needs(signals=(*SAYS, *PAIR)), (S.SCLK, S.MOSI)),
    "a module with its own chip and lights": (Needs(signals=(*I2C, *PAIR, S.LED_DATA), current_ma=LIGHTS, i2c=(0x20,)), ()),
    "a motor for feedback, from RAW": (Needs(signals=I2C, current_ma={"RAW": 40.0}, i2c=(0x5A,)), ()),
}


def with_module(needs: Needs, build: str, *keys: Contact):
    extra = Plugin("extra", Kind.MODULE, "a module made for a test", frozenset({"qmk", "zmk"}), needs, keys=keys,
                   outline=((-5, -5), (5, -5), (5, 5), (-5, 5)))
    builds = {name: replace(b, modules={"rhs": {"inner": "extra"}}) for name, b in TUPLE58.builds.items()}
    return resolve(replace(TUPLE58, builds=builds), build, {**PLUGINS, "extra": extra}).halves["rhs"]


@pytest.mark.parametrize("build", BUILDS)
@pytest.mark.parametrize("name", TO_COME)
def test_it_has_what_a_module_to_come_needs(name, build):
    """And the push button that every half has a place for, beside all of that."""
    needs, lines = TO_COME[name]
    if (name, build) == ("a touch screen", "wired-rgb"):        # its light alone draws too much beside LEDs under the keys
        with pytest.raises(ResolveError, match="last LED"):
            with_module(needs, build)
        return
    signals = (*needs.signals, *lines, *BUTTON)
    assert len({*signals}) == len(signals)
    pins = with_module(replace(needs, signals=signals), build, *(Contact(line, 0.0, 0.0) for line in lines)).pins
    assert {signal: pins[signal].users[-1] for signal in signals} == dict.fromkeys(signals, "extra")


def test_the_page_of_the_port_lists_the_same_modules_to_come():
    page = (Path(__file__).parents[1] / "docs/port.md").read_text().split("## What it has room for")[1].split("##")[0]
    assert [line[2:].rstrip(";.") for line in page.splitlines() if line.startswith("- ")] == [*TO_COME]


@pytest.mark.parametrize(("build", "closed"), [("wired", Jumper.LED_BYPASS), ("wired-rgb", None), ("wireless", Jumper.LED_LINK)])
def test_the_lights_of_a_module_get_their_data_on_every_build(build, closed):
    """After the keys' own, past the places where those are left out, or where there is no cable for the pin of the link."""
    jumpers = with_module(Needs(signals=(S.LED_DATA,), current_ma=LIGHTS), build).jumpers
    assert [jumper for jumper in (Jumper.LED_BYPASS, Jumper.LED_LINK) if jumpers[jumper]] == ([closed] if closed else [])


@pytest.mark.parametrize(("needs", "words"), [
    (Needs(signals=(S.COL2,)), "extra needs col2, which the module port doesn't carry"),
    (Needs(key_current_ma={"5V": 2.0}), "extra needs 5V, which the module port doesn't carry"),
    (Needs(signals=(S.LED_DATA,), current_ma={"3V3": 40.0}), "don't run from RAW"),
    (Needs(signals=(S.COL1, S.ROW0)), "extra needs col1.*row0; of the matrix it can only have col1.*row4"),
    (Needs(signals=(S.ROW4,)), "extra needs row4; of the matrix"),
])
def test_what_it_has_not_is_refused(needs, words):
    with pytest.raises(ResolveError, match=words):
        with_module(needs, "wired")


KEY = Contact(S.MOSI, 0.0, 0.0)


@pytest.mark.parametrize(("signals", "keys", "words"), [
    ((S.MOSI,), (KEY, KEY), "2 keys on mosi"),
    ((S.SCLK,), (KEY,), "a key on mosi, which isn't among the signals"),
    (BUTTON, (Contact(S.ROW4, 0.0, 0.0),), "a key on row4; it can be on gpio1, gpio2, sclk"),
    ((S.MISO,), (Contact(S.MISO, 0.0, 0.0),), "a key on miso"),         # that line says which module it is
])
def test_keys_where_a_module_can_have_none_are_refused(signals, keys, words):
    with pytest.raises(ResolveError, match=words):
        with_module(Needs(signals=signals), "wired", *keys)


@pytest.mark.parametrize("build", BUILDS)
def test_four_keys_and_a_push_button_are_fine(build):
    lines = (S.GPIO1, S.GPIO2, S.SCLK, S.MOSI)
    with_module(Needs(signals=(*lines, *BUTTON)), build, *(Contact(line, 0.0, 0.0) for line in lines))


def test_the_unregulated_supply_is_the_battery_on_a_wireless_build_and_5_v_on_a_wired_one():
    needs = Needs(current_ma={"RAW": 8.0})
    drawn = {build: {rail: use.used_ma for rail, use in with_module(needs, build).rails.items()} for build in BUILDS}
    idle = {build: {rail: use.used_ma for rail, use in with_module(Needs(), build).rails.items()} for build in BUILDS}
    more = {build: {rail: round(ma - idle[build][rail], 6) for rail, ma in rails.items() if ma != idle[build][rail]}
            for build, rails in drawn.items()}
    assert more == {"wired": {"5V": 8.0}, "wired-rgb": {"5V": 8.0}, "wireless": {"RAW": 8.0}}

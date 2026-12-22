"""Every rule of the resolver: Tuple58 passes them all, and one change to it breaks each."""
from dataclasses import replace

import pytest

from tuple_kb.core import parts
from tuple_kb.core.keyboard import Bay, Box, Build, Key
from tuple_kb.core.plugin import ChipPin, Kind, Needs, Plugin
from tuple_kb.core.resolver import ResolveError, Rule, resolve
from tuple_kb.core.signals import Signal as S
from tuple_kb.registry import load_keyboards, load_plugins

PLUGINS = load_plugins()
TUPLE58 = load_keyboards()["tuple58"]
SECOND_BAY = {**TUPLE58.bays, "second": Bay(Box(200, 0, 247, 44))}
SQUARE = ((-5, -5), (5, -5), (5, 5), (-5, 5))


def module(**needs) -> Plugin:
    return Plugin("extra", Kind.MODULE, "a module made for a test", frozenset({"qmk", "zmk"}), Needs(**needs), outline=SQUARE)


def beside_the_trackpad(extra: Plugin):
    """Tuple58 with a second bay, and `extra` in it on the trackpad's half."""
    keyboard = replace(TUPLE58, bays=SECOND_BAY, modules={"rhs": {"inner": "trackpad-tps43", "second": "extra"}})
    return keyboard, {**PLUGINS, "extra": extra}


def with_pins(controller: str, **pins: ChipPin):
    plugin = PLUGINS[controller]
    provides = replace(plugin.provides, pins={**plugin.provides.pins, **pins})
    return {**PLUGINS, controller: replace(plugin, provides=provides)}


def without_pins(controller: str, *holes: str):
    plugin = PLUGINS[controller]
    pins = {hole: pin for hole, pin in plugin.provides.pins.items() if hole not in holes}
    return {**PLUGINS, controller: replace(plugin, provides=replace(plugin.provides, pins=pins))}


def with_build(name: str, **changes):
    return replace(TUPLE58, builds={**TUPLE58.builds, name: replace(TUPLE58.builds[name], **changes)})


def with_keys(*keys: Key):
    return replace(TUPLE58, keys=TUPLE58.keys + keys)


# name: (the one rule it breaks, the build, the keyboard, the plugins, words its message must have)
BROKEN = {
    "no such plugin": (Rule.UNKNOWN, "wired", with_build("wired", link="telepathy"), PLUGINS, ["telepathy"]),
    "a plugin of the wrong kind": (Rule.UNKNOWN, "wired", with_build("wired", link="lipo-500"), PLUGINS, ["lipo-500", "link"]),
    "a third half": (Rule.UNKNOWN, "wired", replace(TUPLE58, modules={"middle": {"inner": "knob-ec11"}}), PLUGINS, ["middle"]),
    "no such bay": (Rule.UNKNOWN, "wired", replace(TUPLE58, modules={"lhs": {"outer": "knob-ec11"}}), PLUGINS, ["outer"]),
    "two modules on one GPIO": (Rule.PIN_CLASH, "wired", *beside_the_trackpad(module(signals=(S.GPIO1,))),
                                ["trackpad-tps43", "extra", "gpio1"]),
    "two modules on the chip select": (
        Rule.PIN_CLASH, "wired",
        replace(TUPLE58, bays=SECOND_BAY, modules={"lhs": {"inner": "extra", "second": "extra-too"}}),
        {**PLUGINS, "extra": module(signals=(S.MODULE_CS,)),
         "extra-too": replace(module(signals=(S.MODULE_CS,)), id="extra-too")}, ["extra", "extra-too", "module-cs"]),
    "a column on the hole of the LED data": (Rule.PIN_CLASH, "wired-rgb", TUPLE58, without_pins("rp2040-ce", "B4"),
                                             ["col5", "led-data", "D8", "rp2040-ce"]),
    "the LED data on a slow pin": (Rule.PIN_FUNCTION, "wired-rgb", TUPLE58,
                                   with_pins("rp2040-ce", D8=ChipPin("GP8", frozenset({"digital"}))), ["led-data", "D8"]),
    "a bus split over two": (
        Rule.PIN_FUNCTION, "wired", beside_the_trackpad(module(signals=(S.MOSI, S.SCLK)))[0],
        {**with_pins("rp2040-ce", D7=ChipPin("GP11", frozenset({"digital", "fast", "spi1.mosi"}))),
         "extra": module(signals=(S.MOSI, S.SCLK))}, ["mosi", "sclk", "spi"]),
    "a controller without the pin": (
        Rule.PIN_FUNCTION, "wired", TUPLE58, without_pins("rp2040-ce", "B1", "B2", "B3", "B4", "B5"),
        ["direct-5x6", "col2", "B1", "M1", "rp2040-ce"]),
    "two devices at one address": (Rule.ADDRESS_CLASH, "wired", *beside_the_trackpad(module(i2c=(0x74,))),
                                   ["trackpad-tps43", "extra", "0x74"]),
    "Bluetooth without a battery": (Rule.FEATURE_MISSING, "wireless", with_build("wireless", power=None), PLUGINS,
                                    ["ble", "battery"]),
    "a 5 V module on battery": (Rule.RAIL_MISSING, "wireless", *beside_the_trackpad(module(current_ma={"5V": 10.0})),
                                ["extra", "5V", "nice-nano"]),
    "a module that draws too much": (Rule.RAIL_OVER, "wired", *beside_the_trackpad(module(current_ma={"3V3": 180.0})),
                                     ["3V3", "200 mA"]),
    "LEDs brighter than USB allows": (
        Rule.USB_OVER, "wired-rgb", TUPLE58,
        {**PLUGINS, "sk6812-mini-e": replace(PLUGINS["sk6812-mini-e"], needs=Needs(signals=(S.LED_DATA,),
                                                                                  key_current_ma={"5V": 9.0}))}, ["500 mA"]),
    "a module larger than its bay": (
        Rule.BAY_FIT, "wired", *beside_the_trackpad(replace(module(), outline=((-24, -5), (24, -5), (24, 5), (-24, 5)))),
        ["extra", "second", "47 x 44"]),
    "a bay on top of a key": (
        Rule.PLACE_CLASH, "wired", replace(TUPLE58, bays={"inner": replace(TUPLE58.bays["inner"], box=Box(100, -53.2, 152.8, -9.2))}),
        PLUGINS, ["bay 'inner'", "column 5"]),
    "two keys at one position": (Rule.MATRIX, "wired", with_keys(Key(x=-1, y=0, row=0, col=0)), PLUGINS, ["row 0, column 0"]),
    "a key outside the matrix": (Rule.MATRIX, "wired", with_keys(Key(x=-1, y=0, row=5, col=0)), PLUGINS, ["row 5", "5 x 6"]),
    "a button without a position": (
        Rule.MATRIX, "wired", replace(TUPLE58, bays={"inner": replace(TUPLE58.bays["inner"], button=None)}), PLUGINS, ["knob-ec11"]),
    "a module for the other firmware": (
        Rule.FIRMWARE, "wired", *beside_the_trackpad(replace(module(), firmware=frozenset({"zmk"}))), ["extra", "qmk"]),
    "builds that need different boards": (
        Rule.BOARD, "wired", replace(TUPLE58, builds={**TUPLE58.builds, "tiny": Build("tiny-controller", "trrs")}),
        {**PLUGINS, "tiny-controller": replace(PLUGINS["rp2040-ce"], id="tiny-controller",
                                               parts={"controller": replace(parts.RP2040_CE, footprint="tiny-14")})},
        ["controller", "tiny-14", "pro-micro-extra-pins"]),
}


@pytest.mark.parametrize("build", TUPLE58.builds)
def test_tuple58_resolves(build):
    assert resolve(TUPLE58, build, PLUGINS).build == build


@pytest.mark.parametrize("name", BROKEN)
def test_a_broken_design_is_refused(name):
    rule, build, keyboard, plugins, words = BROKEN[name]
    with pytest.raises(ResolveError) as error:
        resolve(keyboard, build, plugins)
    assert {p.rule for p in error.value.problems} == {rule}
    text = " ".join(p.text for p in error.value.problems)
    assert [w for w in words if w not in text] == []


def test_every_rule_has_a_design_that_breaks_it():
    assert {case[0] for case in BROKEN.values()} == set(Rule)


def test_rgb_on_the_wireless_build_is_refused():
    with pytest.raises(ResolveError) as error:
        resolve(with_build("wireless", lighting="sk6812-mini-e"), "wireless", PLUGINS)
    assert {p.rule for p in error.value.problems} == {Rule.RAIL_MISSING, Rule.PIN_FUNCTION, Rule.PIN_CLASH, Rule.FIRMWARE}


def test_the_led_bypass_is_closed_for_a_module_with_leds_on_a_half_without():
    keyboard, plugins = beside_the_trackpad(module(signals=(S.LED_DATA,)))
    closed = {b: [side for side, half in resolve(keyboard, b, plugins).halves.items() if half.jumpers["LED bypass"]]
              for b in ("wired", "wired-rgb")}
    assert closed == {"wired": ["rhs"], "wired-rgb": []}
    with pytest.raises(ResolveError) as error:                      # COL5 is on that line there
        resolve(keyboard, "wireless", plugins)
    assert {p.rule for p in error.value.problems} == {Rule.PIN_FUNCTION, Rule.PIN_CLASH}


def test_an_unknown_build_is_refused():
    with pytest.raises(ResolveError, match="no build 'telepathic'; it has wired, wired-rgb, wireless"):
        resolve(TUPLE58, "telepathic", PLUGINS)


def test_every_problem_is_reported_at_once():
    keyboard, plugins = beside_the_trackpad(module(signals=(S.GPIO1,), i2c=(0x74,)))
    with pytest.raises(ResolveError) as error:
        resolve(keyboard, "wired", plugins)
    assert {p.rule for p in error.value.problems} == {Rule.PIN_CLASH, Rule.ADDRESS_CLASH}

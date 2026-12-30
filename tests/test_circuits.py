"""The circuit simulation passes on Tuple58, and each of its checks fails on a circuit broken for it."""
import os
import re
import shutil
from functools import cache
from pathlib import Path

import numpy as np
import pytest

from tuple_kb import verify
from tuple_kb.__main__ import main
from tuple_kb.backends.spice import GROUND, Circuit, SpiceError, run
from tuple_kb.core import values
from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.verify.circuits import checks, leds, link, one_line

ROOT = Path(__file__).parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("ngspice") and "CI" not in os.environ, reason="needs ngspice")


@cache
def design(build):
    return resolve(load_keyboards()["tuple58"], build, load_plugins())


@cache
def clean(build):
    return tuple(checks(design(build)))


def failing(circuit):
    return {c.what for c in circuit(design("wired-rgb")) if not c.ok}


@pytest.mark.parametrize("build", load_keyboards()["tuple58"].builds)
def test_tuple58_passes(build):
    assert [(c.what, c.found) for c in clean(build) if not c.ok] == []


@pytest.mark.parametrize("build, lhs, rhs", [
    ("wired-rgb", "screen-13", "screen-13"),            # draw the most of all beside LEDs
    ("wired-rgb", "knob-oled", "trackpad-tps43"),
    ("wired", "own-controller", "screen-13"),           # one draws the most from 5 V, the other from 3.3 V
    ("wired", "own-controller", "own-controller"),
])
def test_the_modules_that_draw_the_most_pass(build, lhs, rhs):
    design = resolve(*load_keyboards()["tuple58"].with_modules(build, {"lhs": lhs, "rhs": rhs}), load_plugins())
    assert [(c.what, c.found) for c in verify.SUITES["circuit"](design) if not c.ok] == []


def test_a_half_draws_what_its_own_module_does():
    keyboard = load_keyboards()["tuple58"]

    def draws(lhs, rhs):
        return link._draws(resolve(*keyboard.with_modules("wired", {"lhs": lhs, "rhs": rhs}), load_plugins()))
    (touch, screen), (screen_too, touch_too) = draws("own-controller", "screen-13")
    assert (touch, screen) == (touch_too, screen_too) and touch["5V"] > screen["5V"] and touch["3V3"] < screen["3V3"]
    ((one, other),) = draws("knob-ec11", "screen-13")
    assert one == other == screen


def test_a_build_is_checked_for_what_it_has():
    names = {build: {c.what for c in clean(build)} for build in ("wired", "wired-rgb", "wireless", "wireless-trackball")}
    assert names["wireless"] == set()
    assert names["wireless-trackball"] and all("trackball" in name or "sensor" in name for name in names["wireless-trackball"])
    assert {n for n in names["wired-rgb"] - names["wired"]} == {n for n in names["wired-rgb"] if "LED" in n}


PLUG = "plugging in a half "
OFF, RUNNING = PLUG + "without power: ", PLUG + "just unplugged: "
ROOM, LOW, RAIL = "room above the highest pin", "lowest pin", "3.3 V of the half on USB"
INTO = "current into a pin whose supply still rises"
HEARS = "its RX while the other TX sends a zero"


LATE, ANSWER = "the sensor's line: a bit is there after", "the sensor's answer is there after"
ZERO, ONE = "the sensor's zero against a one on MOSI", "the sensor's one against a zero on MOSI"
THROUGH = "current through the sensor's data pin"


def plugging(d):
    return [*link.plugging_in(d, link.OFF), *link.plugging_in(d, link.RUNNING)]


def wrong_port(d):
    return link.computer_on_the_link_jack()


def data(d):
    return link.data()


def sensor(d):
    return one_line.line()


LOWEST, HIGHEST = (f"the sensor's {which} supply for its pins" for which in ("lowest", "highest"))
ABOVE = "the controller's signals over the sensor's supply"
BROKEN = {      # the circuit, what is changed in it: (where, name, value), and the checks that have to fail
    "small resistors at the pins": (plugging, [(values, "LINK_OHMS", 100.0)], {OFF + INTO}),
    "small resistors and no capacitors at the pins": (plugging, [(values, "LINK_OHMS", 100.0), (values, "LINK_FARADS", (0.0, 0.0))],
                                                      {OFF + LOW, RUNNING + LOW}),
    "data contacts touch first": (plugging, [(link, "POWER_TOUCHES", ((60e-6, 60e-6),)), (link, "DATA_TOUCHES", (2e-6,))], {OFF + LOW}),
    "a pin that takes only its own supply": (plugging, [(values, "PIN_ABOVE_SUPPLY", 0.0)], {OFF + ROOM, RUNNING + ROOM}),
    "TX joined to TX": (plugging, [(link, "MEETS", {"tx": "tx", "rx": "rx"})], {OFF + HEARS, RUNNING + HEARS}),
    "a poor USB cable": (plugging, [(values, "USB_CABLE_OHMS", (12.0, 12.0))], {OFF + RAIL}),
    "a computer above USB's limit": (wrong_port, [(values, "USB_DATA_HIGHEST", 5.0)], {"a computer on the link jack: highest pin"}),
    "no resistors in the link": (wrong_port, [(values, "LINK_OHMS", 1.0), (values, "USB_DATA_OHMS", 5.0)],
                                 {"a computer on the link jack: current out of a pin"}),
    "resistors too large for the speed": (data, [(values, "LINK_OHMS", 22e3)], {"link data: a one", "link data: a zero"}),
    "a fuse for half the current": (leds.checks, [(values, "FUSE_OHMS", (0.15, 1.0))], {"supply of the far half's last LED"}),
    "a second diode before RAW": (leds.checks, [(values, "CONTROLLER_DIODE_VOLTS", (0.0, 0.8))], {"supply of the far half's last LED"}),
    "a buffer for 5 V logic": (leds.checks, [(values, "BUFFER_READS_HIGH", 3.5)], {"the controller's one at the LED buffer"}),
    "a buffer that needs 4.5 V": (leds.checks, [(values, "BUFFER_VOLTS", (4.5, 5.5))], {"the LED buffer's lowest supply"}),
    "a large LED resistor": (leds.checks, [(values, "LED_DATA_OHMS", 22e3)], {"LED data: the shortest 0", "LED data: the shortest 1"}),
    "ones and zeros too long": (leds.checks, [(values, "LED_HIGH", {0: 0.45e-6, 1: 1.1e-6})],
                                {"LED data: the longest 0", "LED data: the longest 1"}),
    "no LED resistor": (leds.checks, [(values, "LED_DATA_OHMS", 0.0)], {"LED data: above the LED's supply"}),
    "a small resistor to the sensor": (sensor, [(values, "ONE_LINE_OHMS", 680.0)], {ZERO, ONE, THROUGH}),
    "a large resistor to the sensor": (sensor, [(values, "ONE_LINE_OHMS", 22e3)], {LATE}),
    "the sensor's fastest clock": (sensor, [(values, "ONE_LINE_HZ", 2e6)], {LATE, ANSWER}),
    "the controller's 3.3 V for the sensor's pins": (sensor, [(values, "SENSOR_SUPPLY", values.LOGIC_VOLTS)], {HIGHEST}),
    "a regulator that gives 2.8 V for them": (sensor, [(values, "SENSOR_SUPPLY", (2.8, 2.9))], {ABOVE}),
    "a regulator that gives too little for them": (sensor, [(values, "SENSOR_SUPPLY", (1.6, 3.06))], {LOWEST, ONE}),
}


@pytest.mark.parametrize("fault", BROKEN)
def test_a_broken_circuit_fails(fault, monkeypatch):
    circuit, changes, expected = BROKEN[fault]
    design("wired-rgb")                         # with the values as they are: the resolver would refuse some of the changed ones
    for where, name, value in changes:
        monkeypatch.setattr(where, name, value)
    assert expected <= failing(circuit)


def test_every_check_has_a_circuit_that_fails_it():
    covered = set().union(*(expected for _, _, expected in BROKEN.values()))
    # the just unplugged half's capacitors are full, so it can't pull the other one down
    assert {c.what for c in clean("wired-rgb-trackball")} - covered == {RUNNING + RAIL}


def test_the_figures():
    """A change in a model or a value shows here, even one that still passes."""
    found = {c.what: float(c.found.split()[0]) for c in clean("wired-rgb-trackball")}
    expected = {
        LOWEST: 2.94,
        HIGHEST: 3.06,
        ABOVE: 0.46,
        LATE: 540,
        ZERO: 12,
        ONE: 76,
        THROUGH: 0.67,
        ANSWER: 320,
        OFF + ROOM: 0.26,
        OFF + INTO: 2.7,
        OFF + LOW: -0.41,
        OFF + RAIL: 3.16,
        OFF + HEARS: 0.05,
        RUNNING + ROOM: 0.21,
        RUNNING + LOW: -0.03,
        RUNNING + RAIL: 3.39,
        RUNNING + HEARS: 0.05,
        "a computer on the link jack: highest pin": 3.60,
        "a computer on the link jack: current out of a pin": 5,
        "link data: a one": 2.49,
        "link data: a zero": 0.61,
        "supply of the far half's last LED": 3.73,
        "the LED buffer's lowest supply": 3.73,
        "the controller's one at the LED buffer": 3.15,
        "LED data: the shortest 0": 340,
        "LED data: the longest 0": 359,
        "LED data: the shortest 1": 892,
        "LED data: the longest 1": 909,
        "LED data: above the LED's supply": 0.00,
    }
    assert found.keys() == expected.keys()
    for what, value in expected.items():
        assert found[what] == pytest.approx(value, abs=3 if value > 100 else 0.021), what      # ns, or V and mA


def test_ground_and_5_volts_touch_in_every_order():
    assert {(ground > power) - (ground < power) for ground, power in link.POWER_TOUCHES} == {-1, 0, 1}
    assert max(max(p) for p in link.POWER_TOUCHES) < min(link.DATA_TOUCHES) < link.DATA_LEAVES < link.POWER_LEAVES


def test_a_pin_takes_3_63_volts_only_without_power():
    assert link._takes(np.array([0.0, 0.09, 0.11, 3.3])) == pytest.approx([3.63, 3.63, 0.61, 3.8])


def test_the_limits_are_the_datasheets():
    assert (values.PIN_LOWEST, values.PIN_ABOVE_SUPPLY, values.PIN_UNPOWERED) == (-0.5, 0.5, 3.63)      # RP2040 5.5.3, 5.5.2
    assert (values.PIN_READS_LOW, values.PIN_READS_HIGH, values.PIN_AMPS, values.PINS_AMPS) == (0.8, 2.0, 0.004, 0.05)    # the same
    assert (values.LED_LOWEST_VOLTS, values.LED_READS_LOW, values.LED_READS_HIGH) == (3.7, 0.3, 0.7)    # SK6812 MINI-E
    assert (values.BUFFER_READS_LOW, values.BUFFER_READS_HIGH) == (0.8, 2.1)                            # SN74LV1T34


@pytest.mark.parametrize("page, pattern, what", [
    ("half-board.md", r"last LED gets about ([\d.]+) V", "supply of the far half's last LED"),
    ("power-and-link.md", r"at worst ([\d.]+) V below its limit", RUNNING + ROOM),
    ("power-and-link.md", r"to ([\d.]+) mA at worst", OFF + INTO),
    ("power-and-link.md", r"to (\d+) mA, of the 50 mA", "a computer on the link jack: current out of a pin"),
])
def test_the_figures_on_the_pages(page, pattern, what):
    found = {c.what: c.found for c in clean("wired-rgb")}
    assert re.search(pattern, (ROOT / "docs" / page).read_text())[1] == found[what].split()[0]


def test_the_check_command_reports_every_figure_and_fails_on_a_bad_one(monkeypatch, capsys):
    assert main(["check", "tuple58", "--build", "wired-rgb"]) == 0
    shown = capsys.readouterr().out
    assert all(f"{c.what}: {c.found}" in shown for c in clean("wired-rgb")) and "FAIL" not in shown
    monkeypatch.setattr(values, "USB_DATA_HIGHEST", 5.0)
    monkeypatch.setattr(verify, "SUITES", {"circuit": verify.SUITES["circuit"]})
    assert main(["check", "tuple58", "--build", "wired-rgb"]) == 1
    assert "FAIL  circuit: a computer on the link jack: highest pin: 5.00 V, at most 3.63 V" in capsys.readouterr().out


def test_a_circuit_that_cannot_be_solved_is_an_error():
    c = Circuit()
    c.voltage("a", GROUND, 1.0)
    c.voltage("a", GROUND, 2.0)
    with pytest.raises(SpiceError):
        run(c, ("v(a)",), 1e-6, 1e-8)


def test_the_solver_agrees_with_a_circuit_worked_by_hand():
    c = Circuit()
    c.voltage("in", GROUND, 1.0)
    c.resistor("in", "out", 1e3)
    c.capacitor("out", GROUND, 1e-9)
    wave = run(c, ("v(out)",), 5e-6, 1e-8)
    after_one_time_constant = wave["v(out)"][abs(wave["time"] - 1e-6).argmin()]
    assert after_one_time_constant == pytest.approx(0.632, abs=0.005)

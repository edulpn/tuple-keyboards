"""The circuit simulation passes on Tuple58, and each of its checks fails on a circuit broken for it."""
import os
import re
import shutil
from functools import cache
from pathlib import Path

import pytest

from tuple_kb.__main__ import main
from tuple_kb.backends.spice import GROUND, Circuit, SpiceError, run
from tuple_kb.core import values
from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.verify.circuits import checks, link

ROOT = Path(__file__).parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("ngspice") and "CI" not in os.environ, reason="needs ngspice")


def design(build):
    return resolve(load_keyboards()["tuple58"], build, load_plugins())


@cache
def clean(build):
    return tuple(checks(design(build)))


def failing(build="wired-rgb"):
    return {c.what for c in checks(design(build)) if not c.ok}


@pytest.mark.parametrize("build", ["wired", "wired-rgb", "wireless"])
def test_tuple58_passes(build):
    assert [(c.what, c.found) for c in clean(build) if not c.ok] == []


def test_a_build_is_checked_for_what_it_has():
    names = {build: {c.what for c in clean(build)} for build in ("wired", "wired-rgb", "wireless")}
    assert names["wireless"] == set()
    assert {n for n in names["wired-rgb"] - names["wired"]} == {n for n in names["wired-rgb"] if "LED" in n}


PLUG = "plugging in a half "
OFF, RUNNING = PLUG + "without power: ", PLUG + "just unplugged: "
BROKEN = {      # what is changed: (where, name, value), and checks that have to fail
    "no capacitor at the receiving pin": ([(values, "LINK_FARADS", (0.0, 0.0))],
                                          {OFF + "highest pin", OFF + "lowest pin", RUNNING + "lowest pin"}),
    "a controller that gives 5 V logic": ([(link, "LOGIC", 5.0)], {OFF + "highest pin", RUNNING + "highest pin"}),
    "a poor USB cable": ([(values, "USB_CABLE_OHMS", (12.0, 12.0))], {OFF + "3.3 V of the half on USB"}),
    "a computer above USB's limit": ([(values, "USB_DATA_HIGHEST", 5.0)], {"a computer on the link jack: highest pin"}),
    "resistors too large for the speed": ([(values, "LINK_OHMS", 22e3)], {"link data: a one", "link data: a zero"}),
    "a fuse for half the current": ([(values, "FUSE_OHMS", (0.18, 2.0))], {"supply of the far half's last LED"}),
    "a buffer for 5 V logic": ([(values, "BUFFER_READS_HIGH", 3.5)], {"the controller's one at the LED buffer"}),
    "a buffer that needs 4.5 V": ([(values, "BUFFER_VOLTS", (4.5, 5.5))], {"the LED buffer's lowest supply"}),
    "a large LED resistor": ([(values, "LED_DATA_OHMS", 22e3)], {"LED data: the shortest 0", "LED data: the shortest 1"}),
    "ones and zeros too long": ([(values, "LED_HIGH", {0: 0.45e-6, 1: 1.1e-6})],
                                {"LED data: the longest 0", "LED data: the longest 1"}),
    "no LED resistor": ([(values, "LED_DATA_OHMS", 0.0)], {"LED data: above the LED's supply"}),
}


@pytest.mark.parametrize("fault", BROKEN)
def test_a_broken_circuit_fails(fault, monkeypatch):
    changes, expected = BROKEN[fault]
    for where, name, value in changes:
        monkeypatch.setattr(where, name, value)
    assert expected <= failing()


def test_every_check_has_a_circuit_that_fails_it():
    covered = set().union(*(expected for _, expected in BROKEN.values()))
    # the just unplugged half's capacitors are full, so it can't pull the other one down
    assert {c.what for c in clean("wired-rgb")} - covered == {RUNNING + "3.3 V of the half on USB"}


def test_the_figures_on_the_half_board_page():
    page = (ROOT / "docs" / "half-board.md").read_text()
    found = {c.what: c.found for c in clean("wired-rgb")}
    assert re.search(r"last LED gets about ([\d.]+ V)", page)[1] == found["supply of the far half's last LED"].split(",")[0]


def test_the_check_command_reports_every_figure_and_fails_on_a_bad_one(monkeypatch, capsys):
    assert main(["check", "tuple58", "--build", "wired-rgb"]) == 0
    shown = capsys.readouterr().out
    assert all(f"{c.what}: {c.found}" in shown for c in clean("wired-rgb")) and "FAIL" not in shown
    monkeypatch.setattr(values, "USB_DATA_HIGHEST", 5.0)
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

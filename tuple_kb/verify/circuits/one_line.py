"""A sensor that sends and receives on one line, at a controller that has two.

The sensor's line is on MISO, and MOSI reaches it through a resistor. So what the controller sends has to charge the line
through that resistor in time, and what the sensor sends has to win against a MOSI that is held the other way. The sensor has
a supply of its own for its pins, a little under the controller's.
"""
from collections.abc import Iterator

import numpy as np

from tuple_kb.backends.spice import GROUND, Circuit, run_all
from tuple_kb.core import values as v
from tuple_kb.core.check import Check, at_least, at_most
from tuple_kb.core.resolver import Design
from tuple_kb.core.signals import Signal

START = 100e-9
SPREAD = 0.95, 1.05                                             # of the resistor
SENSOR_OHMS = v.SENSOR_DRIVES * v.SENSOR_SUPPLY[1] / 1e-3       # its output at its weakest


def checks(design: Design) -> Iterator[Check]:
    modules = {module.id: module for half in design.halves.values() for module in half.modules.values() if module.carrier}
    if any({Signal.MOSI, Signal.MISO} == set(part.nets.values()) for module in modules.values() for part in module.carrier.parts.values()):
        yield from line()


def line() -> Iterator[Check]:
    half_clock = 0.5 / v.ONE_LINE_HZ
    yield at_least("the sensor's lowest supply for its pins", v.SENSOR_SUPPLY[0], v.SENSOR_VOLTS[0], "V")
    yield at_most("the sensor's highest supply for its pins", v.SENSOR_SUPPLY[1], v.SENSOR_VOLTS[1], "V")
    yield at_most("the controller's signals over the sensor's supply", v.LOGIC_VOLTS[1] - v.SENSOR_SUPPLY[0], v.SENSOR_INPUT_ABOVE, "V")
    corners = [(volts, supply) for volts in v.LOGIC_VOLTS for supply in v.SENSOR_SUPPLY]
    jobs = {(*at, one): (_line(*at, one, answers=False), ("v(line)",), 4 * half_clock, 2e-9) for at in corners for one in (0, 1)}
    late = []
    for (_, supply, one), wave in zip(jobs, run_all(list(jobs.values())), strict=True):
        level = wave["v(line)"] / supply
        there = level >= v.SENSOR_READS_HIGH if one else level <= v.SENSOR_READS_LOW
        late.append(wave["time"][len(there) - np.argmin(there[::-1])] - START if there[-1] else np.inf)
    yield at_most("the sensor's line: a bit is there after", max(late) * 1e9, (half_clock - v.SENSOR_SETUP) * 1e9, "ns", 0)

    jobs = {(*at, one): (_line(*at, one, answers=True), ("v(line)", "v(mosi)"), 4 * half_clock, 2e-9) for at in corners for one in (0, 1)}
    waves = dict(zip(jobs, run_all(list(jobs.values())), strict=True))
    answers = {bit: [waves[*at, 1 - bit]["v(line)"][-1] / at[0] for at in corners] for bit in (0, 1)}
    low, high = v.LOGIC_VOLTS
    reads_low = min(v.PIN_READS_LOW / high, v.NRF_READS[0])                 # RP2040 and nRF52840, of the supply
    reads_high = max(v.PIN_READS_HIGH / low, v.NRF_READS[1])
    yield at_most("the sensor's zero against a one on MOSI", max(answers[0]) * 100, reads_low * 100, "% of 3.3 V", 0)
    yield at_least("the sensor's one against a zero on MOSI", min(answers[1]) * 100, reads_high * 100, "% of 3.3 V", 0)
    amps = max(abs(wave["v(mosi)"][-1] - wave["v(line)"][-1]) for wave in waves.values()) / (SPREAD[0] * v.ONE_LINE_OHMS)
    yield at_most("current through the sensor's data pin", amps * 1e3, 1.0, "mA")
    yield at_most("the sensor's answer is there after", v.SENSOR_LATE * 1e9, half_clock * 1e9, "ns", 0)


def _line(volts: float, supply: float, one: int, *, answers: bool) -> Circuit:
    """MOSI changes to `one`; if the sensor answers, it holds its line at the opposite."""
    c = Circuit()
    c.waveform("pin", GROUND, [(0.0, volts * (1 - one)), (START, volts * (1 - one)), (START + 3e-9, volts * one)])
    c.resistor("pin", "mosi", v.PIN_DRIVE_OHMS[0] if answers else v.PIN_DRIVE_OHMS[1])
    c.resistor("mosi", "line", v.ONE_LINE_OHMS * SPREAD[0 if answers else 1])
    c.capacitor("line", GROUND, v.MODULE_LINE_FARADS, (supply if answers else volts) * (1 - one))
    if answers:
        c.voltage("sensor", GROUND, supply * (1 - one))
        c.resistor("sensor", "line", SENSOR_OHMS)
    return c

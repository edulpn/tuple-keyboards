"""The LEDs: does the last one get enough voltage, and does the first one read its data?"""
from collections.abc import Iterator

import numpy as np

from tuple_kb.backends.spice import GROUND, Circuit, run_all
from tuple_kb.core import values as v
from tuple_kb.core.check import Check, at_least, at_most
from tuple_kb.core.plugin import Kind
from tuple_kb.core.resolver import Design

TRACE_HENRIES, TRACE_FARADS = 80e-9, 12e-12     # 150 mm of 0.25 mm track, from the buffer to the first LED
BITS = (0, 1, 1, 0, 1, 0, 0, 1)


def checks(design: Design) -> Iterator[Check]:
    if any(p.kind == Kind.LIGHTING for p in design.halves["lhs"].plugins):
        lowest, highest = supply(design)
        yield at_least("supply of the far half's last LED", lowest, v.LED_LOWEST_VOLTS, "V")
        yield from _data(lowest, highest)


def supply(design: Design) -> tuple[float, float]:
    """Volts at an LED: the far half's last one with everything lit, and the near half's first one with nothing on."""
    all_amps = design.usb.used_ma / 1000
    far_amps = max(sum(rail.used_ma for rail in half.rails.values()) for half in design.halves.values()) / 1000
    raw = v.USB_VOLTS[0] - v.CONTROLLER_DIODE_VOLTS[1] - all_amps * (v.USB_CABLE_OHMS[1] + v.CONTROLLER_FUSE_OHMS[1])
    return raw - far_amps * (2 * v.FUSE_OHMS[1] + v.LINK_CABLE_OHMS[1] + sum(v.BOARD_OHMS)), v.USB_VOLTS[1]


def _data(lowest: float, highest: float) -> Iterator[Check]:
    yield at_least("the LED buffer's lowest supply", lowest, v.BUFFER_VOLTS[0], "V")
    yield at_least("the controller's one at the LED buffer", v.LOGIC_VOLTS[0] - 0.05, v.BUFFER_READS_HIGH, "V")
    # the LED's levels are fractions of the supply that drives the data, so the widths are the same at any supply
    waves = run_all([(_first_led(highest, ohms), ("v(led)",), (len(BITS) + 0.5) * v.LED_BIT, 2e-9) for ohms in v.BUFFER_DRIVE_OHMS])
    widths = {0: [], 1: []}
    peaks = []
    for wave in waves:
        time, level = wave["time"], wave["v(led)"] / highest
        peaks.append(wave["v(led)"].max() - highest)
        for i, bit in enumerate(BITS):
            now = (time >= i * v.LED_BIT) & (time < (i + 1) * v.LED_BIT)
            widths[bit] += [_seconds(time[now], level[now] > threshold) for threshold in (v.LED_READS_HIGH, v.LED_READS_LOW)]
    for bit, (shortest, longest) in v.LED_ACCEPTS.items():
        yield at_least(f"LED data: the shortest {bit}", min(widths[bit]) * 1e9, shortest * 1e9, "ns", 0)
        yield at_most(f"LED data: the longest {bit}", max(widths[bit]) * 1e9, longest * 1e9, "ns", 0)
    yield at_most("LED data: above the LED's supply", max(peaks), 0.5, "V")


def _seconds(time: np.ndarray, is_high: np.ndarray) -> float:
    return float(np.sum(np.diff(time) * is_high[1:]))


def _first_led(volts: float, ohms: float) -> Circuit:
    points = [(0.0, 0.0)]
    for i, bit in enumerate(BITS):
        start, end = i * v.LED_BIT + 10e-9, i * v.LED_BIT + 10e-9 + v.LED_HIGH[bit]
        points += [(start, 0.0), (start + 3e-9, volts), (end, volts), (end + 3e-9, 0.0)]
    c = Circuit()
    c.waveform("buffer", GROUND, points)
    c.resistor("buffer", "track", ohms + v.LED_DATA_OHMS)
    c.capacitor("track", GROUND, TRACE_FARADS / 2)
    c.inductor("track", "led", TRACE_HENRIES)
    c.capacitor("led", GROUND, TRACE_FARADS / 2 + v.LED_FARADS)
    return c

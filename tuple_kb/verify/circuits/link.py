"""The cable between the halves: is it safe to plug in or pull out while powered, and does its data arrive?

In a USB-C plug every contact slides along its own partner only, and ground and 5 V touch before the data lines and
leave after them. So what can go wrong is the rush of current into the other half, and what the data lines carry
between two halves that are not in the same state.
"""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from itertools import product

import numpy as np

from tuple_kb.backends.spice import GROUND, Circuit, run, run_all
from tuple_kb.core import values as v
from tuple_kb.core.check import Check, at_least, at_most
from tuple_kb.core.resolver import Design

RAIL_FARADS = 13e-6             # a half's 5 V line: 10 uF on the controller, and 100 nF at each LED
LOGIC_FARADS = 10e-6
LOGIC = v.LOGIC_VOLTS[1]
CONTROLLER_NEEDS = 3.0          # V on its 3.3 V rail, or it may restart
LINES = ("tx", "rx")
MEETS = {"tx": "rx", "rx": "tx"}        # through a straight cable: the jack swaps the pair on the half that is turned over

# s: when the contacts close and open again. In the USB-C specification's drawings (figure 3-1) 5 V leads the data by
# 0.20 mm, give or take 0.10: 100 us is the shortest of that at 1 m/s. Ground should lead 5 V, and here may also follow it.
POWER_TOUCHES = ((2e-6, 2e-6), (2e-6, 60e-6), (60e-6, 2e-6))        # (ground, 5 V)
DATA_TOUCHES, DATA_LEAVES, POWER_LEAVES, END = (160e-6, 300e-6), 500e-6, 600e-6, 700e-6


@dataclass(frozen=True)
class State:
    """A half when the plug goes in."""
    name: str
    on_usb: bool = False
    charged: bool = True        # its capacitors are full and its controller runs


ON_USB, OFF, RUNNING = State("on USB", on_usb=True), State("without power", charged=False), State("just unplugged")


@dataclass(frozen=True)
class Corner:
    """The 5 V supply at its strongest or weakest, from the computer to the controller's RAW pin."""
    volts: float
    ohms: float


def _corners() -> tuple[Corner, Corner]:
    strong = Corner(v.USB_VOLTS[1], v.USB_CABLE_OHMS[0] + v.CONTROLLER_FUSE_OHMS[0])
    weak = Corner(v.USB_VOLTS[0] - v.CONTROLLER_DIODE_VOLTS[1], v.USB_CABLE_OHMS[1] + v.CONTROLLER_FUSE_OHMS[1])
    return strong, weak


def checks(design: Design) -> Iterator[Check]:
    if "5V" not in design.halves["lhs"].rails:                  # no cable in this build
        return
    for other in (OFF, RUNNING):
        yield from plugging_in(design, other)
    yield from computer_on_the_link_jack()
    yield from data()


def _half(c: Circuit, name: str, state: State, supply: Corner, amps: Mapping[str, float], sends: float, regulator: float) -> None:
    """From the jack's contacts to the controller's pins. `sends` is the level on its TX pin, `regulator` the current that
    its 3.3 V can give."""
    ground, rail, logic = f"{name}.gnd", f"{name}.5v", f"{name}.3v3"
    c.resistor(f"{name}.jack.5v", rail, v.FUSE_OHMS[0])
    c.capacitor(rail, ground, RAIL_FARADS, supply.volts if state.charged else 0.0)
    c.capacitor(logic, ground, LOGIC_FARADS, LOGIC if state.charged else 0.0)
    if state.on_usb:
        c.voltage(f"{name}.usb", ground, supply.volts)
        c.resistor(f"{name}.usb", rail, supply.ohms)
    # the controller's 3.3 V regulator, and what the half draws once each supply is up
    c.current(rail, logic, f"max(0, min({regulator}, (min(v({rail},{ground})-0.3, {LOGIC})-v({logic},{ground}))/0.2))")
    c.element(logic, ground, ((0, 0), (1.8, 0), (CONTROLLER_NEEDS, amps["3V3"]), (6.0, amps["3V3"])))
    c.element(rail, ground, ((0, 0), (2.0, 0), (v.LED_LOWEST_VOLTS, amps["5V"]), (6.0, amps["5V"])))
    for line in LINES:
        pin = f"{name}.{line}"
        c.resistor(f"{name}.jack.{line}", pin, v.LINK_OHMS)
        c.capacitor(f"{name}.jack.{line}", ground, v.LINK_SURGE_FARADS, sends if state.charged and line == "tx" else 0.0)
        c.capacitor(pin, ground, v.PIN_FARADS + v.LINK_FARADS[0], sends if state.charged and line == "tx" else 0.0)
        if line == "tx" and state.charged:
            c.voltage(f"{pin}.out", ground, sends)
            c.resistor(f"{pin}.out", pin, v.PIN_DRIVE_OHMS[0])
        else:
            c.resistor(pin, logic, v.PIN_PULL_UP_OHMS)
        if not state.charged:       # the worst a pin can do above its supply is to conduct: 1 V at `clamp` is 1 A
            c.current(pin, f"{pin}.clamp", f"max(0, v({pin},{logic})-{v.PIN_ABOVE_SUPPLY})")
            c.resistor(f"{pin}.clamp", logic, 1.0)


def plugging_in(design: Design, other: State) -> Iterator[Check]:
    """The cable joins a half on USB to the other one, and is pulled out again. It may already be in either of them."""
    signals = [f"v({half}.{line},{half}.gnd)" for half in "ab" for line in (*LINES, "3v3")]
    if not other.charged:
        signals += [f"v(b.{line}.clamp,b.3v3)" for line in LINES]
    jobs, senders = [], []
    for (near, far), supply, cable_in, (ground_touches, power_touches), data_touches, sends, regulator in product(
            _draws(design), _corners(), "ab", POWER_TOUCHES, DATA_TOUCHES, (0.0, LOGIC),
            v.REGULATOR_AMPS if not other.charged else v.REGULATOR_AMPS[1:]):
        c = Circuit()
        _half(c, "a", ON_USB, supply, near, sends, v.REGULATOR_AMPS[1])
        _half(c, "b", other, supply, far, sends, regulator)
        c.resistor("a.gnd", GROUND, 1e-3)
        c.resistor("b.gnd", GROUND, 10e6)                       # only the cable joins the halves' grounds
        plugged = "b" if cable_in == "a" else "a"
        ends = {"5v": "jack.5v", "gnd": "gnd", "tx": "jack.tx", "rx": "jack.rx"}
        across = {"5v": "5v", "gnd": "gnd", **MEETS}
        touching = {"5v": (power_touches, POWER_LEAVES), "gnd": (ground_touches, POWER_LEAVES),
                    "tx": (data_touches, DATA_LEAVES), "rx": (data_touches, DATA_LEAVES)}
        for wire, end in ends.items():
            here = f"{cable_in}.{end}"
            c.resistor(here, f"{wire}.wire", v.LINK_CABLE_OHMS[0] / 2)
            c.inductor(f"{wire}.wire", f"{wire}.plug", v.LINK_CABLE_HENRIES / 2)
            c.contact(f"{wire}.plug", f"{plugged}.{ends[across[wire]]}", touching[wire], 0.01)
        for line in LINES:                                      # half of the cable's capacitance at each of its ends
            c.capacitor(f"{cable_in}.jack.{line}", f"{cable_in}.gnd", v.LINK_CABLE_FARADS / 2)
            c.capacitor(f"{line}.plug", "gnd.plug", v.LINK_CABLE_FARADS / 2)
        jobs.append((c, signals, END, 1e-7))
        senders.append(sends)
    waves = run_all(jobs)
    joined = [w["v(b.rx,b.gnd)"][(w["time"] > DATA_LEAVES - 50e-6) & (w["time"] < DATA_LEAVES)].max()
              for w, sends in zip(waves, senders, strict=True) if sends == 0.0]
    pins = [(w[f"v({half}.{line},{half}.gnd)"], w[f"v({half}.3v3,{half}.gnd)"]) for w in waves
            for half in ("ab" if other.charged else "a") for line in LINES]
    where = f"plugging in a half {other.name}"
    yield at_least(f"{where}: room above the highest pin", min(float((_takes(supply) - pin).min()) for pin, supply in pins), 0.0, "V")
    if not other.charged:       # its own supply may still be rising when the data arrives
        into = max(w[f"v(b.{line}.clamp,b.3v3)"].max() for w in waves for line in LINES)
        yield at_most(f"{where}: current into a pin whose supply still rises", into * 1000, v.PIN_AMPS * 1000, "mA", 1)
    lowest = min(w[f"v({half}.{line},{half}.gnd)"].min() for w in waves for half in "ab" for line in LINES)
    yield at_least(f"{where}: lowest pin", lowest, v.PIN_LOWEST, "V")
    yield at_least(f"{where}: 3.3 V of the half on USB", min(w["v(a.3v3,a.gnd)"].min() for w in waves), CONTROLLER_NEEDS, "V")
    yield at_most(f"{where}: its RX while the other TX sends a zero", max(joined), v.PIN_READS_LOW, "V")


def _draws(design: Design) -> list[tuple[Mapping[str, float], Mapping[str, float]]]:
    """Amps by rail, of the half on USB and of the other one. If one half draws the most on every rail, both as that one, which is the
    worst; otherwise each its own, both ways round."""
    lhs, rhs = ({rail: half.rails[rail].used_ma / 1000 for rail in ("3V3", "5V")} for half in design.halves.values())
    for one, other in ((lhs, rhs), (rhs, lhs)):
        if all(one[rail] >= other[rail] for rail in one):
            return [(one, one)]
    return [(lhs, rhs), (rhs, lhs)]


def _takes(supply: np.ndarray) -> np.ndarray:
    """The highest voltage a pin may have, for the chip's 3.3 V at the same moment."""
    return np.where(supply < 0.1, v.PIN_UNPOWERED, supply + v.PIN_ABOVE_SUPPLY)


def computer_on_the_link_jack() -> Iterator[Check]:
    """Plugged into the wrong jack, a computer drives the data lines high, at a pin that may have no power, or low against
    a pin that sends a one."""
    yield at_most("a computer on the link jack: highest pin", v.USB_DATA_HIGHEST, v.PIN_UNPOWERED, "V")
    amps = v.LOGIC_VOLTS[1] / (v.PIN_DRIVE_OHMS[0] + v.LINK_OHMS + v.USB_DATA_OHMS)
    yield at_most("a computer on the link jack: current out of a pin", amps * 1000, v.PINS_AMPS * 1000, "mA", 0)


def data() -> Iterator[Check]:
    """One controller sends to the other through the whole cable, with every value at its weakest."""
    bits, bit, high = (1, 0, 1, 0, 0, 1, 1, 0, 1, 1, 1, 0, 0, 0, 1), 1 / v.LINK_BAUD, v.LOGIC_VOLTS[0]
    points = [(0.0, high)]                                      # the line rests high
    for i, (before, now) in enumerate(zip(bits, bits[1:], strict=False), 1):
        if before != now:
            points += [(i * bit, high * before), (i * bit + 20e-9, high * now)]
    c = Circuit()
    c.waveform("out", GROUND, points)
    c.resistor("out", "tx", v.PIN_DRIVE_OHMS[1])
    c.capacitor("tx", GROUND, v.PIN_FARADS + v.LINK_FARADS[1], high)
    c.resistor("tx", "jack", v.LINK_OHMS)
    c.capacitor("jack", GROUND, v.LINK_CABLE_FARADS + 2 * v.LINK_SURGE_FARADS, high)
    c.resistor("jack", "rx", v.LINK_OHMS)
    c.capacitor("rx", GROUND, v.PIN_FARADS + v.LINK_FARADS[1], high)
    c.resistor("rx", GROUND, 50e3)                              # the pull of an input set up the wrong way
    wave = run(c, ("v(rx)",), len(bits) * bit, bit / 200)
    # the receiver looks at the middle of a bit; it may be a quarter of a bit off either way
    seen = [wave["v(rx)"][abs(wave["time"] / bit - i - 0.5) < 0.25] for i in range(len(bits))]
    ground_shift = 0.25 * v.LINK_CABLE_OHMS[1] / 2 + 0.05       # V, between the halves' grounds with the LEDs on
    yield at_least("link data: a one", min(s.min() for s, b in zip(seen, bits, strict=True) if b) - ground_shift,
                   v.PIN_READS_HIGH, "V")
    yield at_most("link data: a zero", max(s.max() for s, b in zip(seen, bits, strict=True) if not b) + ground_shift,
                  v.PIN_READS_LOW, "V")

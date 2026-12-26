"""The cable between the halves: is it safe to plug in or pull out while powered, and does its data arrive?

In a USB-C plug every contact slides along its own partner only, and ground and 5 V touch before the data lines and
leave after them. So what can go wrong is the rush of current into the other half, and what the data lines carry
between two halves that are not in the same state.
"""
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import product

from tuple_kb.backends.spice import GROUND, Circuit, run, run_all
from tuple_kb.core import values as v
from tuple_kb.core.check import Check, at_least, at_most
from tuple_kb.core.resolver import Design

RAIL_FARADS = 13e-6             # a half's 5 V line: 10 uF on the controller, and 100 nF at each LED
LOGIC_FARADS = 10e-6
LOGIC = v.LOGIC_VOLTS[1]
CONTROLLER_NEEDS = 3.0          # V on its 3.3 V rail, or it may restart

# s: when the contacts close and open again. The specification gives the order, power before data, but no distance:
# 100 us is 0.05 mm of a plug pushed in at 0.5 m/s. Ground and 5 V may touch in either order.
POWER_TOUCHES = ((2e-6, 2e-6), (2e-6, 60e-6), (60e-6, 2e-6))        # (ground, 5 V)
DATA_TOUCHES, DATA_LEAVES, POWER_LEAVES, END = (160e-6, 300e-6), 500e-6, 600e-6, 700e-6


@dataclass(frozen=True)
class State:
    """A half when the plug goes in."""
    name: str
    on_usb: bool = False
    charged: bool = True        # its capacitors are full and its controller runs


ON_USB, OFF, RUNNING = State("on USB", on_usb=True), State("without power", charged=False), State("just unplugged")


def checks(design: Design) -> Iterator[Check]:
    if "5V" not in design.halves["lhs"].rails:                  # no cable in this build
        return
    for other in (OFF, RUNNING):
        yield from _plugging_in(design, other)
    yield from _computer_on_the_link_jack()
    yield from _data()


def _half(c: Circuit, name: str, state: State, amps: float, sends: float) -> None:
    """From the jack's contacts to the controller's pins. `sends` is the level on its TX pin."""
    ground, rail, logic = f"{name}.gnd", f"{name}.5v", f"{name}.3v3"
    c.resistor(f"{name}.jack.5v", rail, v.FUSE_OHMS[0])
    c.capacitor(rail, ground, RAIL_FARADS, v.USB_VOLTS[1] if state.charged else 0.0)
    c.capacitor(logic, ground, LOGIC_FARADS, LOGIC if state.charged else 0.0)
    if state.on_usb:
        c.voltage(f"{name}.usb", ground, v.USB_VOLTS[1])
        c.resistor(f"{name}.usb", rail, v.USB_CABLE_OHMS[0] + v.CONTROLLER_FUSE_OHMS[0])
    # the controller's 3.3 V regulator, and what the half draws from it
    c.current(rail, logic, f"max(0, min(0.5, (min(v({rail},{ground})-0.3, {LOGIC})-v({logic},{ground}))/0.2))")
    c.element(logic, ground, ((0, 0), (1.8, 0), (CONTROLLER_NEEDS, amps), (6.0, amps)))
    for line, level in (("tx", sends), ("rx", None)):
        pin = f"{name}.{line}"
        c.resistor(f"{name}.jack.{line}", pin, v.LINK_OHMS)
        c.capacitor(pin, ground, v.PIN_FARADS + (v.LINK_FARADS[0] if line == "rx" else 0.0))
        if level is not None and state.charged:
            c.voltage(f"{pin}.out", ground, level)
            c.resistor(f"{pin}.out", pin, v.PIN_DRIVE_OHMS[0])
        else:
            c.resistor(pin, logic, v.PIN_PULL_UP_OHMS)


def _plugging_in(design: Design, other: State) -> Iterator[Check]:
    """The cable from a half on USB goes into the other one, and out again. The data lines close at several moments."""
    amps = max(half.rails["3V3"].used_ma for half in design.halves.values()) / 1000
    pins = [f"v({half}.{line},{half}.gnd)" for half in "ab" for line in ("tx", "rx")]
    logic = "v(a.3v3,a.gnd)"
    jobs = []
    for (ground_touches, power_touches), data_touches, level in product(POWER_TOUCHES, DATA_TOUCHES, (0.0, LOGIC)):
        c = Circuit()
        _half(c, "a", ON_USB, amps, level)
        _half(c, "b", other, amps, level)
        c.resistor("a.gnd", GROUND, 1e-3)
        c.resistor("b.gnd", GROUND, 10e6)                   # only the cable joins the halves' grounds
        # TX of one half meets RX of the other: the half boards are the same, one turned over
        for mine, theirs, touching in (("a.jack.5v", "b.jack.5v", (power_touches, POWER_LEAVES)),
                                       ("a.gnd", "b.gnd", (ground_touches, POWER_LEAVES)),
                                       ("a.jack.tx", "b.jack.rx", (data_touches, DATA_LEAVES)),
                                       ("a.jack.rx", "b.jack.tx", (data_touches, DATA_LEAVES))):
            c.resistor(mine, f"{mine}.wire", v.LINK_CABLE_OHMS[0] / 2)
            c.inductor(f"{mine}.wire", f"{mine}.plug", v.LINK_CABLE_HENRIES / 2)
            c.contact(f"{mine}.plug", theirs, touching, 0.01)
        for line in ("tx", "rx"):
            for end in ("", ".plug"):                       # half of the cable's capacitance at each of its ends
                c.capacitor(f"a.jack.{line}{end}", f"a.gnd{end}", v.LINK_CABLE_FARADS / 2)
        jobs.append((c, (*pins, logic), END, 1e-7))
    waves = run_all(jobs)
    where = f"plugging in a half {other.name}"
    yield at_most(f"{where}: highest pin", max(w[p].max() for w in waves for p in pins), v.PIN_VOLTS[1], "V")
    yield at_least(f"{where}: lowest pin", min(w[p].min() for w in waves for p in pins), v.PIN_VOLTS[0], "V")
    yield at_least(f"{where}: 3.3 V of the half on USB", min(w[logic].min() for w in waves), CONTROLLER_NEEDS, "V")


def _computer_on_the_link_jack() -> Iterator[Check]:
    """Plugged into the wrong jack, a computer drives the data lines, at pins that may have no power."""
    yield at_most("a computer on the link jack: highest pin", v.USB_DATA_HIGHEST, v.PIN_VOLTS[1], "V")


def _data() -> Iterator[Check]:
    """One controller sends to the other through the whole cable, with every value at its weakest."""
    bits, bit, high = (1, 0, 1, 0, 0, 1, 1, 0, 1, 1, 1, 0, 0, 0, 1), 1 / v.LINK_BAUD, v.LOGIC_VOLTS[0]
    points = [(0.0, high)]                                      # the line rests high
    for i, (before, now) in enumerate(zip(bits, bits[1:], strict=False), 1):
        if before != now:
            points += [(i * bit, high * before), (i * bit + 20e-9, high * now)]
    c = Circuit()
    c.waveform("out", GROUND, points)
    c.resistor("out", "jack", v.PIN_DRIVE_OHMS[1] + v.LINK_OHMS)
    c.capacitor("jack", GROUND, v.LINK_CABLE_FARADS, high)
    c.resistor("jack", "pin", v.LINK_OHMS)
    c.capacitor("pin", GROUND, v.PIN_FARADS + v.LINK_FARADS[1], high)
    c.resistor("pin", GROUND, 50e3)                             # the pull of an input set up the wrong way
    wave = run(c, ("v(pin)",), len(bits) * bit, bit / 200)
    # the receiver looks at the middle of a bit; it may be a quarter of a bit off either way
    seen = [wave["v(pin)"][abs(wave["time"] / bit - i - 0.5) < 0.25] for i in range(len(bits))]
    ground_shift = 0.25 * v.LINK_CABLE_OHMS[1] / 2 + 0.05       # V, between the halves' grounds with the LEDs on
    yield at_least("link data: a one", min(s.min() for s, b in zip(seen, bits, strict=True) if b) - ground_shift,
                   v.PIN_READS_HIGH, "V")
    yield at_most("link data: a zero", max(s.max() for s, b in zip(seen, bits, strict=True) if not b) + ground_shift,
                  v.PIN_READS_LOW, "V")

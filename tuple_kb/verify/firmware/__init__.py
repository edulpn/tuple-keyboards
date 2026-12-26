"""The firmware's source files, read back and held against the half board: does every key and signal end up on the pin that the
copper leads to? Whether it compiles is for QMK's and ZMK's own tools, in CI."""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from math import dist

from tuple_kb.build import firmware, module_board
from tuple_kb.build.half_board import lay_out
from tuple_kb.core import values
from tuple_kb.core.check import Check
from tuple_kb.core.resolver import Design
from tuple_kb.core.signals import Jumper, Signal
from tuple_kb.verify.firmware import read

NFC = {"P0.09", "P0.10"}
CLOSE = 0.02                                    # key pitches: ZMK's layout is in hundredths


@dataclass(frozen=True)
class Copper:
    """What the half board joins to what, on one half of one build."""
    nets: Mapping[str, str]                     # controller pin: net
    keys: Mapping[tuple[float, float], tuple[str, str]]     # where a switch is, in key pitches: its column's and its row's net
    button: tuple[str, str] | None              # a module's push button


def checks(design: Design) -> Iterator[Check]:
    yield from compare(design, firmware.SOURCES[design.firmware](design))


def compare(design: Design, files: Mapping[str, str]) -> Iterator[Check]:
    copper = {side: _copper(design, side) for side in design.halves}
    said = read.READERS[design.firmware](files)
    yield _none("every key is on its switch's row and column", list(_keys(said, copper)), f"{len(said.keys)} keys")
    yield _none("each knob is on its encoder's contacts", list(_knobs(design, said, copper)), f"{len(said.knobs)} on this keyboard")
    if design.firmware == "qmk":
        yield _none("the halves can talk", list(_link(said, copper)), f"TX, RX and {values.LINK_BAUD} baud")
        yield _none("I2C is on the module's lines", list(_i2c(design, said, copper)), "SDA and SCL" if said.i2c[0] else "not used")
        yield _none("each half knows its side", list(_hand(design, said, copper)), "by the RHS jumper, with a pull-up")
    else:
        rows = {pin for side in said.rows for pin in said.rows[side]} | {pin for side in said.columns for pin in said.columns[side]}
        yield Check("the NFC pins are ordinary ones", said.nfc_freed or not rows & NFC, "freed" if said.nfc_freed else "still the radio's")
        yield Check("any key wakes a sleeping half", said.wakes, "wakeup-source" if said.wakes else "the matrix doesn't wake it")


def _copper(design: Design, side: str) -> Copper:
    board, half = lay_out(design), design.halves[side]
    parts = {part.ref: part for part in board.parts}
    holes = {hole: str(net) for hole, net in parts["controller"].nets.items()}
    if half.jumpers[Jumper.COL5]:               # it joins its two pads
        ends = {str(net) for net in parts["jumper-col5"].nets.values()}
        holes = {hole: str(Signal.COL5) if net in ends else net for hole, net in holes.items()}
    nets = {pin.name: holes[hole] for hole, pin in design.controller.provides.pins.items() if hole in holes}
    diodes = {str(part.nets["A"]): part for part in board.parts if part.ref.startswith("key-diodes-")}
    keys = {}
    for switch in (part for part in board.parts if part.ref.startswith("key-switches-")):
        (diode,) = (diodes[str(net)] for net in switch.nets.values() if str(net) in diodes)
        keys[switch.at[0] / design.pitch[0], -switch.at[1] / design.pitch[1]] = _ends(switch, diode)
    pressed = any(module.needs.button for module in half.modules.values())
    return Copper(nets, keys, _ends(parts["module-button"], parts["button-diode"]) if pressed else None)


def _ends(switch, diode) -> tuple[str, str]:
    """From the column through the switch to the diode's anode, and out of its cathode to the row."""
    (column,) = {str(net) for net in switch.nets.values()} - {str(diode.nets["A"])}
    return column, str(diode.nets["K"])


def _keys(said: "read.Said", copper: Mapping[str, Copper]) -> Iterator[str]:
    """Which switch a key is comes from its place alone: the lhs as it is, the rhs mirrored."""
    places = copper["lhs"].keys
    first = min(places, key=lambda at: (round(at[1]), at[0]))           # the upper left one, first in both firmwares too
    left, top = said.keys[0].x - first[0], said.keys[0].y - first[1]
    width = max(key.x + key.w / 2 for key in said.keys)
    met = set()
    for key in said.keys:
        side = "lhs" if key.x < width / 2 else "rhs"
        at = ((key.x if side == "lhs" else width - key.x) - left, key.y - top)
        nearest = min(places, key=lambda place: dist(at, place))
        found = nearest if dist(at, nearest) < CLOSE else "button"
        wanted = copper[side].button if found == "button" else copper[side].keys[found]
        nets = tuple(copper[side].nets.get(pin, "nothing") for pin in (key.column, key.row))
        if key.side != side or wanted != nets:
            yield f"{side}, {at[0]:.2f} {at[1]:.2f}: {' and '.join(nets)} on {key.side}, its copper is {wanted}"
        met.add((side, found))
    missing = {(side, at) for side in copper for at in copper[side].keys} | {(s, "button") for s in copper if copper[s].button}
    if missing - met:
        yield f"not in the firmware: {sorted(missing - met, key=str)[:3]}"


def _knobs(design: Design, said: "read.Said", copper: Mapping[str, Copper]) -> Iterator[str]:
    wanted = {}
    for side, half in design.halves.items():
        for module in half.modules.values():
            if module.encoder:
                pads = next(p for p in module_board.lay_out(module).parts if p.ref == "encoder").nets
                wanted[side] = (str(pads["A"]), str(pads["B"]))
    found = {side: tuple(copper[side].nets.get(pin, "nothing") for pin in pins) for side, pins in said.knobs.items()}
    if found != wanted:
        yield f"{found}, the boards have {wanted}"


def _link(said: "read.Said", copper: Mapping[str, Copper]) -> Iterator[str]:
    for side, half in copper.items():
        nets = tuple(half.nets.get(pin, "nothing") for pin in said.link)
        if nets != (Signal.LINK_TX, Signal.LINK_RX):
            yield f"{side}: TX and RX are on {' and '.join(nets)}"
    if said.baud != values.LINK_BAUD:
        yield f"{said.baud} baud, simulated at {values.LINK_BAUD}"


def _i2c(design: Design, said: "read.Said", copper: Mapping[str, Copper]) -> Iterator[str]:
    for side, half in design.halves.items():
        nets = tuple(copper[side].nets.get(pin, "nothing") for pin in said.i2c)
        if any(module.needs.i2c for module in half.modules.values()) and nets != (Signal.SDA, Signal.SCL):
            yield f"{side}: {' and '.join(said.i2c)} are on {' and '.join(nets)}"


def _hand(design: Design, said: "read.Said", copper: Mapping[str, Copper]) -> Iterator[str]:
    for side, half in copper.items():
        if half.nets.get(said.hand) != Signal.HAND:
            yield f"{side}: it reads {half.nets.get(said.hand, 'nothing')}"
        if design.halves[side].jumpers[Jumper.RHS] != (side == "rhs"):
            yield f"{side}: its RHS jumper is the wrong way"
    if not said.hand_pulled_up:
        yield "the left half's pin is loose"


def _none(what: str, faults: list[str], good: str) -> Check:
    return Check(what, not faults, "; ".join(faults[:3]) or good)

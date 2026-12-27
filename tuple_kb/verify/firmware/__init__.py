"""The firmware's source files, read back and held against the half board and the keymap: does every key and signal end up on the pin
that the copper leads to, and is everything switched on that the parts need? And does every module's description say what is on its
board? Whether it compiles is for QMK's and ZMK's own tools, in CI."""
from collections.abc import Callable, Iterator, Mapping
from math import dist

from tuple_kb.build import firmware
from tuple_kb.build.firmware import common, keycodes
from tuple_kb.core import values
from tuple_kb.core.check import Check
from tuple_kb.core.keyboard import Box
from tuple_kb.core.plugin import Kind
from tuple_kb.core.resolver import Design
from tuple_kb.core.signals import Jumper, Signal
from tuple_kb.verify.firmware import modules, read, settings
from tuple_kb.verify.firmware.copper import Copper, copper

NFC = {"P0.09", "P0.10"}
CLOSE = 0.02                                    # key pitches: ZMK's layout is in hundredths
ON_USB = "lhs"                                  # the wireless half that talks to the computer
LINES = (Signal.GPIO1, Signal.GPIO2, Signal.SCLK, Signal.MOSI, Signal.MISO, Signal.MODULE_CS)       # as a description numbers them
GRID = (6, 5)                                   # columns and rows that are kept for a cartridge, and the button below them
KNOBS = 3
BUTTON = (str(Signal.COL1), str(Signal.ROW4))
Place = tuple[float, float] | str               # a switch, by where it is, or a position kept for a cartridge


def checks(design: Design) -> Iterator[Check]:
    yield from compare(design, firmware.SOURCES[design.firmware](design))


def compare(design: Design, files: Mapping[str, str]) -> Iterator[Check]:
    joins = {side: copper(design, side) for side in design.halves}
    said = read.READERS[design.firmware](files)
    yield _none("every key is on its switch's row and column", _keys(design, said, joins), f"{len(said.keys)} keys")
    yield _none("every key and knob does what the keymap says", _keymap(design, said), f"{len(said.layers)} layers")
    yield _none("a cartridge's keys are where its code counts them", _kept(design, said), f"from {said.first_kept} on")
    yield _none("a cartridge's lines are the port's", _lines(design, said, joins), ", ".join(LINES))
    yield _none("I2C is on the port's lines", _i2c(said, joins), "SDA and SCL")
    yield _none("every knob and pointer of a cartridge is heard", _heard(said), "on both halves")
    yield Check("the shared data line isn't faster than simulated", said.one_line_hz <= values.ONE_LINE_HZ,
                f"up to {said.one_line_hz / 1e3:.0f} kHz")
    yield _none("each module's description is of its board", modules.mistakes(design), "lines, knob, button and sensor")
    yield _none("what the parts need is switched on", settings.missing(design, files), "every setting is there")
    if design.firmware == "qmk":
        yield _none("the halves can talk", _link(said, joins), f"TX, RX and {values.LINK_BAUD} baud")
        yield _none("each half knows its side", _hand(design, said, joins), "by the RHS jumper, with a pull-up")
        yield _none("the LEDs are the board's", _leds(design, said, joins),
                    f"{len(said.leds.order)}, at most {said.leds.brightness} of 255" if said.leds else "none")
    else:
        rows = {pin for side in said.rows for pin in said.rows[side]} | {pin for side in said.columns for pin in said.columns[side]}
        yield Check("the NFC pins are ordinary ones", said.nfc_freed or not rows & NFC, "freed" if said.nfc_freed else "still the radio's")
        yield Check("each half knows its side", said.turned == ("rhs",), f"turned: {' and '.join(said.turned) or 'neither'}")
        yield Check("any key wakes a sleeping half", said.wakes, "wakeup-source" if said.wakes else "the matrix doesn't wake it")
        yield Check("a half that isn't used goes to sleep", said.sleeps, "on" if said.sleeps else "off")
        yield Check("one half talks to the computer", said.joined == (ON_USB,), " and ".join(said.joined) or "neither")


def _place(design: Design, said: read.Said, joins: Mapping[str, Copper]) -> Callable[[read.Key], tuple[str, Place]]:
    """Which switch a key is comes from its place alone: the lhs as it is, the rhs mirrored."""
    places = joins["lhs"].keys
    (bay,) = (_in_pitches(bay.box, design.pitch) for bay in design.keyboard.bays.values())
    first = min(places, key=lambda at: (round(at[1]), at[0]))           # the upper left one, first in both firmwares too
    left, top = said.keys[0].x - first[0], said.keys[0].y - first[1]
    width = max(key.x + key.w / 2 for key in said.keys)

    def place(key: read.Key) -> tuple[str, Place]:
        side = "lhs" if key.x < width / 2 else "rhs"
        at = ((key.x if side == "lhs" else width - key.x) - left, key.y - top)
        nearest = min(places, key=lambda one: dist(at, one))
        return side, nearest if dist(at, nearest) < CLOSE else _in_bay(bay, at, side)
    return place


def _in_pitches(box: Box, pitch: tuple[float, float]) -> tuple[float, float, float, float]:
    """Left, top, right and bottom, with y towards you."""
    return box.x0 / pitch[0], -box.y1 / pitch[1], box.x1 / pitch[0], -box.y0 / pitch[1]


def _in_bay(bay: tuple[float, float, float, float], at: tuple[float, float], side: str) -> str:
    """The rhs's place comes mirrored and its cartridge is turned: what is left of the two is top for bottom."""
    columns, rows = GRID
    x0, y0, x1, y1 = bay
    column, row = int((at[0] - x0) / (x1 - x0) * columns), int((at[1] - y0) / (y1 - y0) * (rows + 1))
    if row == rows:
        return "button"
    return f"column {column}, row {rows - 1 - row if side == 'rhs' else row} of a cartridge"


def _wanted(copper: Copper, found: Place) -> tuple[str, str]:
    """The column and the row, by the copper or, on a cartridge, by its description."""
    if isinstance(found, tuple):
        return copper.keys[found]
    if found == "button":
        return copper.button or BUTTON
    column, row = found.removeprefix("column ").removesuffix(" of a cartridge").split(", row ")
    return read.kept(int(column)), str(Signal(f"row{row}"))


def _keys(design: Design, said: read.Said, joins: Mapping[str, Copper]) -> Iterator[str]:
    place, met = _place(design, said, joins), set()
    for key in said.keys:
        side, found = place(key)
        wanted = _wanted(joins[side], found)
        nets = tuple(joins[side].nets.get(pin, pin or "nothing") for pin in (key.column, key.row))
        if key.side != side or wanted != nets:
            yield f"{side}, {found}: {' and '.join(nets)} on {key.side}, its copper is {wanted}"
        met.add((side, found))
    missing = {(side, at) for side in joins for at in (*joins[side].keys, "button")} - met
    if missing or len(met) != len(said.keys):
        yield f"not in the firmware or there twice: {sorted(missing, key=str)[:3]}"
    if not said.plain:
        yield "a pin is active low, so keys would seem held"


def _keymap(design: Design, said: read.Said) -> Iterator[str]:
    layers = common.layers(design)
    known = [layer.name for layer in layers]

    def code(name: str) -> str:
        return keycodes.qmk(name, known, bool(said.leds)) if design.firmware == "qmk" else keycodes.zmk(name, known)
    if list(said.numbered) != known:
        yield f"the layers are numbered {', '.join(said.numbered)} instead of {', '.join(known)}"
    if len(said.layers) != len(layers):
        yield f"{len(said.layers)} layers instead of {len(layers)}"
    turns = {"qmk": "CARTRIDGE, CARTRIDGE", "zmk": "&cart_turn"}[design.firmware]
    for layer, (codes, turned) in zip(layers, said.layers, strict=False):
        wanted = [code(name) for name in common.names(design, layer)]
        if list(codes) != wanted:
            yield f"{layer.name}: {[pair for pair in zip(codes, wanted, strict=False) if pair[0] != pair[1]][:3] or len(codes)}"
        if list(turned) != [turns] * len(design.halves) * KNOBS:
            yield f"{layer.name}: its knobs do {turned}"


def _kept(design: Design, said: read.Said) -> Iterator[str]:
    """The code works out a key's half, row and column from its number alone."""
    columns, rows = GRID
    own = 2 * len(design.keyboard.keys)
    if said.first_kept != own:
        yield f"from {said.first_kept} on, and the keyboard's own keys end at {own}"
    one = [(read.kept(column), f"row{row}") for row in range(rows) for column in range(columns)] + [BUTTON]
    wanted = [(side, *key) for side in design.halves for key in one]
    names = {side: {**{pin: f"row{i}" for i, pin in enumerate(said.rows[side])},
                    **{pin: f"col{i}" for i, pin in enumerate(said.columns[side])}} for side in design.halves}
    found = [(key.side, *(names[key.side].get(pin, pin) for pin in (key.column, key.row))) for key in said.keys[own:]]
    if found != wanted:
        yield f"in another order: {[pair for pair in zip(found, wanted, strict=False) if pair[0] != pair[1]][:2] or len(found)}"


def _lines(design: Design, said: read.Said, joins: Mapping[str, Copper]) -> Iterator[str]:
    functions = {pin.name: pin.functions for pin in design.controller.provides.pins.values()}
    for side, half in joins.items():
        nets = tuple(half.nets.get(pin, "nothing") for pin in said.lines[side])
        if nets != LINES:
            yield f"{side}: {', '.join(nets)}"
        voltages = said.voltages[side]
        if tuple(half.nets.get(pin, "nothing") for pin in voltages) != LINES[:2]:
            yield f"{side}: the voltages are those of {', '.join(voltages)}"
        if any("analog" not in functions.get(pin, ()) for pin in voltages):
            yield f"{side}: {' and '.join(voltages)} can't measure a voltage"


def _i2c(said: read.Said, joins: Mapping[str, Copper]) -> Iterator[str]:
    for side, half in joins.items():
        nets = tuple(half.nets.get(pin, "nothing") for pin in said.i2c[side])
        if nets != (Signal.SDA, Signal.SCL):
            yield f"{side}: {' and '.join(said.i2c[side])} are on {' and '.join(nets)}"


def _heard(said: read.Said) -> Iterator[str]:
    if set(said.knobs) != set(read.SIDES) or set(said.knobs.values()) != {KNOBS}:
        yield f"{dict(said.knobs)} knobs, {KNOBS} are kept on each half"
    if set(said.pointers) != set(read.SIDES):
        yield f"the pointer of {' and '.join(said.pointers) or 'neither half'}"


def _link(said: read.Said, joins: Mapping[str, Copper]) -> Iterator[str]:
    for side, half in joins.items():
        nets = tuple(half.nets.get(pin, "nothing") for pin in said.link)
        if nets != (Signal.LINK_TX, Signal.LINK_RX):
            yield f"{side}: TX and RX are on {' and '.join(nets)}"
    if said.baud != values.LINK_BAUD:
        yield f"{said.baud} baud, simulated at {values.LINK_BAUD}"
    if missing := {"split", "both ways at once", "UART", "USB tells which half is first"} - set(said.joined):
        yield f"not switched on: {', '.join(sorted(missing))}"


def _hand(design: Design, said: read.Said, joins: Mapping[str, Copper]) -> Iterator[str]:
    for side, half in joins.items():
        if half.nets.get(said.hand) != Signal.HAND:
            yield f"{side}: it reads {half.nets.get(said.hand, 'nothing')}"
        if design.halves[side].jumpers[Jumper.RHS] != (side == "rhs"):
            yield f"{side}: its RHS jumper is the wrong way"
    if not said.hand_pulled_up:
        yield "no pull-up, so the lhs's pin is loose"


def _leds(design: Design, said: read.Said, joins: Mapping[str, Copper]) -> Iterator[str]:
    fitted = {side: next((p for p in half.plugins if p.kind is Kind.LIGHTING), None) for side, half in design.halves.items()}
    if not said.leds or not all(fitted.values()):
        if said.leds or any(fitted.values()):
            yield "in the firmware or on the board, but not in both"
        return
    place = _place(design, said, joins)
    order = [place(key) if key else "no key" for key in said.leds.order]
    if order != [(side, at) for side in joins for at in joins[side].leds]:
        yield "not in the order of the data line"
    if list(said.leds.split) != [len(half.leds) for half in joins.values()]:
        yield f"{said.leds.split} on the halves, the boards have {[len(half.leds) for half in joins.values()]}"
    for side, half in joins.items():
        if (net := half.nets.get(said.leds.pin, "nothing")) != Signal.LED_DATA:
            yield f"{side}: the data is on {net}"
        if said.leds.brightness > fitted[side].needs.brightness:
            yield f"{side}: up to {said.leds.brightness}, the supply is made for {fitted[side].needs.brightness}"


def _none(what: str, wrong: Iterator[str], fine: str) -> Check:
    found = list(wrong)
    return Check(what, not found, "; ".join(found[:3]) or fine)

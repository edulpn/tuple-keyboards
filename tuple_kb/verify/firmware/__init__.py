"""The firmware's source files, read back and held against the half board and the keymap: does every key and signal end up on the pin
that the copper leads to, and is everything switched on that the parts need? Whether it compiles is for QMK's and ZMK's own tools,
in CI."""
import re
from collections.abc import Callable, Iterator, Mapping
from math import dist

from tuple_kb.build import firmware, module_board
from tuple_kb.build.firmware import common, keycodes
from tuple_kb.core import values
from tuple_kb.core.check import Check
from tuple_kb.core.plugin import Kind
from tuple_kb.core.resolver import Design
from tuple_kb.core.signals import Jumper, Signal
from tuple_kb.verify.firmware import read, settings
from tuple_kb.verify.firmware.copper import Copper, copper

NFC = {"P0.09", "P0.10"}
CLOSE = 0.02                                    # key pitches: ZMK's layout is in hundredths


def checks(design: Design) -> Iterator[Check]:
    yield from compare(design, firmware.SOURCES[design.firmware](design))


def compare(design: Design, files: Mapping[str, str]) -> Iterator[Check]:
    joins = {side: copper(design, side) for side in design.halves}
    said = read.READERS[design.firmware](files)
    yield _none("every key is on its switch's row and column", _keys(said, joins), f"{len(said.keys)} keys")
    yield _none("every key and knob does what the keymap says", _keymap(design, said), f"{len(said.layers)} layers")
    yield _none("each knob is on its encoder's contacts", _knobs(design, said, joins), f"{len(said.knobs)} on this keyboard")
    yield _none("each pointer is on its pins and heard", _pointers(design, said, joins), f"{len(said.pointers)} on this keyboard")
    yield _none("each pointer is set as its module says", _tuned(design, said), "sensor, turn, layers and the rest")
    yield _none("what the parts need is switched on", settings.missing(design, files), "every setting is there")
    if design.firmware == "qmk":
        yield _none("the halves can talk", _link(said, joins), f"TX, RX and {values.LINK_BAUD} baud")
        yield _none("each half knows its side", _hand(design, said, joins), "by the RHS jumper, with a pull-up")
        yield _none("the LEDs are the board's", _leds(design, said, joins),
                    f"{len(said.leds.order)}, at most {said.leds.brightness} of 255" if said.leds else "none")
    else:
        rows = {pin for side in said.rows for pin in said.rows[side]} | {pin for side in said.columns for pin in said.columns[side]}
        yield Check("the NFC pins are ordinary ones", said.nfc_freed or not rows & NFC, "freed" if said.nfc_freed else "still the radio's")
        yield Check("any key wakes a sleeping half", said.wakes, "wakeup-source" if said.wakes else "the matrix doesn't wake it")
        yield Check("a half that isn't used goes to sleep", said.sleeps, "on" if said.sleeps else "off")
        wanted = next((side for side, half in design.halves.items() for module in half.modules.values() if module.pointer), "lhs")
        yield Check("the half with the pointer talks to the computer", said.joined == (wanted,), " and ".join(said.joined) or "neither")


def _place(said: read.Said, joins: Mapping[str, Copper]) -> Callable[[read.Key], tuple[str, tuple[float, float] | str]]:
    """Which switch a key is comes from its place alone: the lhs as it is, the rhs mirrored."""
    places = joins["lhs"].keys
    first = min(places, key=lambda at: (round(at[1]), at[0]))           # the upper left one, first in both firmwares too
    left, top = said.keys[0].x - first[0], said.keys[0].y - first[1]
    width = max(key.x + key.w / 2 for key in said.keys)

    def place(key: read.Key) -> tuple[str, tuple[float, float] | str]:
        side = "lhs" if key.x < width / 2 else "rhs"
        at = ((key.x if side == "lhs" else width - key.x) - left, key.y - top)
        nearest = min(places, key=lambda one: dist(at, one))
        return side, nearest if dist(at, nearest) < CLOSE else "button"
    return place


def _keys(said: read.Said, joins: Mapping[str, Copper]) -> Iterator[str]:
    place, met = _place(said, joins), set()
    for key in said.keys:
        side, found = place(key)
        wanted = joins[side].button if found == "button" else joins[side].keys[found]
        nets = tuple(joins[side].nets.get(pin, "nothing") for pin in (key.column, key.row))
        if key.side != side or wanted != nets:
            yield f"{side}, {found}: {' and '.join(nets)} on {key.side}, its copper is {wanted}"
        met.add((side, found))
    missing = {(side, at) for side in joins for at in joins[side].keys} | {(s, "button") for s in joins if joins[s].button}
    if missing - met:
        yield f"not in the firmware: {sorted(missing - met, key=str)[:3]}"
    if not said.idle_low:
        yield "a row isn't pulled down or a pin is active low, so keys would seem held"


def _keymap(design: Design, said: read.Said) -> Iterator[str]:
    layers = design.keyboard.layers
    known = [layer.name for layer in layers]
    sides = list(design.halves if design.firmware == "qmk" else common.encoders(design))       # QMK's halves always have a knob

    def code(name: str) -> str:
        return (keycodes.qmk if design.firmware == "qmk" else keycodes.zmk)(name, known, common.lacks(design))
    if list(said.numbered) != known:
        yield f"the layers are numbered {', '.join(said.numbered)} instead of {', '.join(known)}"
    if len(said.layers) != len(layers):
        yield f"{len(said.layers)} layers instead of {len(layers)}"
    for layer, (codes, turns) in zip(layers, said.layers, strict=False):
        wanted = [code(name) for name in common.names(design, layer)]
        if list(codes) != wanted:
            yield f"{layer.name}: {[pair for pair in zip(codes, wanted, strict=False) if pair[0] != pair[1]][:3] or len(codes)}"
        turned = [tuple(map(code, common.turns(design, layer, side))) for side in sides] if common.encoders(design) else []
        if list(turns) != turned and (turns or layer.knob[:2] != ("___", "___")):
            yield f"{layer.name}: its knobs do {turns} instead of {turned}"


def _knobs(design: Design, said: read.Said, joins: Mapping[str, Copper]) -> Iterator[str]:
    wanted = {}
    for side, half in design.halves.items():
        for module in half.modules.values():
            if module.encoder:
                pads = next(p for p in module_board.lay_out(module).parts if p.ref == "encoder").nets
                wanted[side] = (str(pads["A"]), str(pads["B"]), 4 * module.encoder.pulses / module.encoder.detents)
    found = {side: (*(joins[side].nets.get(pin, "nothing") for pin in (knob.a, knob.b)), knob.steps) for side, knob in said.knobs.items()}
    if found != wanted:
        yield f"A, B and steps per click are {found}, the boards have {wanted}"


LINES = (Signal.GPIO1, Signal.GPIO2, Signal.SCLK, Signal.MOSI, Signal.MISO, Signal.MODULE_CS)       # as pointing/core/port.h has them


def _pointers(design: Design, said: read.Said, joins: Mapping[str, Copper]) -> Iterator[str]:
    wanted = {side: module for side, half in design.halves.items() for module in half.modules.values() if module.pointer}
    if set(said.pointers) != set(wanted):
        yield f"on {sorted(said.pointers) or 'neither half'}, the modules are on {sorted(wanted) or 'neither'}"
    for side, pointer in said.pointers.items():
        known = joins[side].nets                # only the lines that this build's modules use have a net here
        for net, pin in (*zip(LINES, pointer.lines, strict=False), *zip((Signal.SDA, Signal.SCL), pointer.i2c, strict=True)):
            if side in wanted and net in wanted[side].needs.signals and known.get(pin) != net:
                yield f"{side}: {net} is looked for on {pin}, which has {known.get(pin, 'nothing')}"
        if len(pointer.lines) != len(LINES):
            yield f"{side}: {len(pointer.lines)} lines instead of {len(LINES)}"
        if not pointer.heard:
            yield f"{side}: what it reports doesn't reach the computer"
        if side in wanted and Signal.SCLK in wanted[side].needs.signals and pointer.hz > values.ONE_LINE_HZ:
            yield f"{side}: a clock of up to {pointer.hz / 1e3:.0f} kHz, simulated at {values.ONE_LINE_HZ / 1e3:.0f}"


def _tuned(design: Design, said: read.Said) -> Iterator[str]:
    """settings.c, against the module's description. A module on the rhs goes in turned by half a turn."""
    def layers(text: str) -> set[str]:
        return {said.numbered[int(number)] for number in re.findall(r"1 << (\d+)", text)}
    for side, half in design.halves.items():
        for module in half.modules.values():
            if not module.pointer or side not in said.pointers:
                continue
            wants, has = module.pointer, dict(said.pointers[side].values)
            found = {
                "sensor": (has["sensor"], f"SENSOR_{wants.sensor.upper()}"),
                "turn": (int(has["turn"]) * 90, (wants.turn + (180 if side == "rhs" else 0)) % 360),
                "scrolling layers": (layers(has["scroll_layers"]), set(wants.scroll_layers)),
                "slow layers": (layers(has["slow_layers"]), set(wants.slow_layers)),
                "taps": (has["taps"], str(wants.taps).lower()),
                "supply": (has["on_battery"] == "true", design.firmware == "zmk"),
                **{name: (int(has[name]), getattr(wants, name)) for name in ("cpi", "speed", "scroll_step", "typing_ms")},
            }
            yield from (f"{side}: {name} {is_} instead of {wanted}" for name, (is_, wanted) in found.items() if is_ != wanted)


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
    place = _place(said, joins)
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

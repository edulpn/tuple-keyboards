"""The firmware's source files, read back and held against the half board and the keymap: does every key and signal end up on the pin
that the copper leads to, and is everything switched on that the parts need? Whether it compiles is for QMK's and ZMK's own tools,
in CI."""
import itertools
import re
from collections.abc import Callable, Iterator, Mapping
from math import dist

from tuple_kb.build import firmware, module_board
from tuple_kb.build.firmware import common, keycodes
from tuple_kb.core import values
from tuple_kb.core.check import Check
from tuple_kb.core.firmware import BUTTON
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
    yield _none("every key is on its switch's row and column", _keys(design, said, joins), f"{len(said.keys)} keys")
    yield _none("every key and knob does what the keymap says", _keymap(design, said), f"{len(said.layers)} layers")
    yield _none("the port's lines are on their pins, and a pointer and a knob are heard", _bays(said, joins), "on both halves")
    yield _none("every module is told apart and run as its board is wired", _modules(design, said), ", ".join(m.id for m in design.modules))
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
        yield Check("the rhs talks to the computer", said.joined == ("rhs",), " and ".join(said.joined) or "neither")


def _place(said: read.Said, joins: Mapping[str, Copper]) -> Callable[[read.Key], tuple[str, tuple[float, float] | str]]:
    """Which switch a key is comes from its place alone: the lhs as it is, the rhs mirrored."""
    first = min(joins["lhs"].keys, key=lambda at: (round(at[1]), at[0]))           # the upper left one, first in both firmwares too
    left, top = said.keys[0].x - first[0], said.keys[0].y - first[1]
    width = max(key.x + key.w / 2 for key in said.keys)

    def place(key: read.Key) -> tuple[str, tuple[float, float] | str]:
        side = "lhs" if key.x < width / 2 else "rhs"
        at = ((key.x if side == "lhs" else width - key.x) - left, key.y - top)
        nearest = min(joins[side].keys, key=lambda one: dist(at, one))
        return side, nearest if dist(at, nearest) < CLOSE else "no switch"
    return place


def _keys(design: Design, said: read.Said, joins: Mapping[str, Copper]) -> Iterator[str]:
    place, met, own = _place(said, joins), set(), sum(len(half.keys) for half in joins.values())
    for key in said.keys[:own]:
        side, found = place(key)
        wanted = joins[side].keys.get(found)
        nets = tuple(joins[side].nets.get(pin, "nothing") for pin in (key.column, key.row))
        if key.side != side or wanted != nets:
            yield f"{side}, {found}: {' and '.join(nets)} on {key.side}, its copper is {wanted}"
        met.add((side, found))
    missing = {(side, at) for side in joins for at in joins[side].keys}
    if missing - met:
        yield f"not in the firmware: {sorted(missing - met, key=str)[:3]}"
    yield from _keys_on_modules(design, said.keys[own:], joins)
    if not said.idle_low:
        yield "a row isn't pulled down or a pin is active low, so keys would seem held"


def _keys_on_modules(design: Design, keys: tuple[read.Key, ...], joins: Mapping[str, Copper]) -> Iterator[str]:
    """For each half the push button, on the position that the matrix leaves free, and then the keys of all modules in their order."""
    count = len(common.keys_on_modules(design))
    if [key.side for key in keys] != [side for side in joins for _ in range(1 + count)]:
        yield f"{len(keys)} places for keys on modules instead of {1 + count} a half"
        return
    for i, (side, half) in enumerate(joins.items()):
        button, *others = keys[i * (1 + count):(i + 1) * (1 + count)]
        if (nets := tuple(half.nets.get(pin, "nothing") for pin in (button.column, button.row))) != BUTTON:
            yield f"{side}: a module's push button is on {' and '.join(nets)}"
        if (numbers := [key.number for key in others]) != [*range(count)]:
            yield f"{side}: the keys of modules are {numbers}"


def _keymap(design: Design, said: read.Said) -> Iterator[str]:
    layers = design.keyboard.layers
    known = [layer.name for layer in layers]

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
        turned = [tuple(map(code, turn)) for turn in common.turns(design, layer)] * len(design.halves)
        if list(turns) != turned and (turned or {*itertools.chain(*turns)} - {code("___")}):
            yield f"{layer.name}: its knobs and sliders do {turns} instead of {turned}"


ADC_INPUTS = ("4", "5", "6", "7")          # AIN0 to AIN3 on TI's ADS1115 in VSSOP-10, SBAS444E figure 4-2
LINES = (Signal.GPIO1, Signal.GPIO2, Signal.SCLK, Signal.MOSI, Signal.MISO, Signal.MODULE_CS)       # as modules/core/port.h has them


def _bays(said: read.Said, joins: Mapping[str, Copper]) -> Iterator[str]:
    for side, bay in said.bays.items():
        if len(bay.lines) != len(LINES):
            yield f"{side}: {len(bay.lines)} lines instead of {len(LINES)}"
        for net, pin in (*zip(LINES, bay.lines, strict=False), *zip((Signal.SDA, Signal.SCL), bay.i2c, strict=True)):
            if joins[side].nets.get(pin) != net:
                yield f"{side}: {net} is looked for on {pin}, which has {joins[side].nets.get(pin, 'nothing')}"
        if not bay.heard:
            yield f"{side}: what a pointer reports doesn't reach the computer"
        if not bay.turns:
            yield f"{side}: a knob does nothing"
        if bay.hz > values.ONE_LINE_HZ:
            yield f"{side}: a clock of up to {bay.hz / 1e3:.0f} kHz, simulated at {values.ONE_LINE_HZ / 1e3:.0f}"


def _modules(design: Design, said: read.Said) -> Iterator[str]:
    """modules.c, against the copper of every module's board."""
    wanted, first = {}, 0
    for module in design.modules:
        parts = module_board.lay_out(module).parts
        nets = [{str(net) for net in part.nets.values()} for part in parts]
        ends = {"GND": "STRAP_LOW", "3V3": "STRAP_HIGH"}
        held = tuple(next((ends[end] for end in ends if {line, end} in nets), "STRAP_OPEN") for line in (Signal.MISO, Signal.MODULE_CS))
        if held == ("STRAP_OPEN", "STRAP_OPEN"):
            if not module.pointer or module.pointer.sensor not in said.pointing:
                yield f"nothing tells {module.id}"
            if module.dims_leds:
                yield f"nothing says that {module.id} dims the LEDs"
            continue
        address = f"0x{module.needs.i2c[0]:02X}" if held == ("STRAP_HIGH", "STRAP_OPEN") else "0"
        if (*held, address) in wanted:
            yield f"{module.id} says that it is another module"
        encoder = next((part.nets for part in parts if part.ref == "encoder"), None)
        if encoder and (encoder["A"], encoder["B"]) != (Signal.GPIO1, Signal.GPIO2):
            yield f"{module.id}: A and B are on {encoder['A']} and {encoder['B']}"
        switches = sorted((part for part in parts if part.ref.startswith("switch-")), key=lambda part: (-part.at[1], part.at[0]))
        lines = [str(net) for part in switches for net in part.nets.values() if net != "GND"]
        pulled = lines and all({"3V3", line} in nets for line in lines)
        sliders = sorted((part for part in parts if part.ref.startswith("slider-")), key=lambda part: part.at[0])
        inputs = next((part.nets for part in parts if part.ref == "adc"), {})
        if [slider.nets["2"] for slider in sliders] != [inputs.get(pin) for pin in ADC_INPUTS[:len(sliders)]]:
            yield f"{module.id}: its sliders aren't on the ADC's inputs in their order"
        keys = len(lines) or module.chip_keys
        wanted[*held, address] = {
            "knob": str(4 * module.encoder.pulses // module.encoder.detents) if encoder else "0", "lines": lines,
            "first": str(first) if keys else "0", "keys": str(keys), "pulled": "true" if pulled else "false",
            "screen": str(module.screen.height if module.screen else 0), "sliders": str(len(sliders)),
            "dims": str(module.dims_leds).lower(),
            "sensor": module.pointer.sensor.upper() if module.pointer else "NO_SENSOR"}
        first += keys
    found = {}
    for one in said.modules:
        names = [f"LINE_{line.name.removeprefix('MODULE_')}" for line in LINES]
        lines = [str(LINES[names.index(name)]) for name in re.findall(r"LINE_\w+", one.get("key_lines", ""))]
        found[one["miso"], one["cs"], one.get("address", "0")] = {
            "knob": one.get("knob", "0"), "lines": lines,
            "first": one.get("first_key", "0"), "keys": one.get("keys", "0"), "pulled": one.get("own_pulls", "false"),
            "screen": one.get("screen", "0"), "sliders": one.get("sliders", "0"),
            "dims": one.get("dims_leds", "false"), "sensor": one.get("sensor", "NO_SENSOR")}
    yield from (f"{held}: {found.get(held)} instead of {wanted.get(held)}" for held in {*wanted, *found}
                if found.get(held) != wanted.get(held))


def _tuned(design: Design, said: read.Said) -> Iterator[str]:
    """modules.c, against each module's description. On the rhs a module goes in turned by half a turn, which core/pointer.c sees to."""
    def layers(text: str) -> set[str]:
        return {said.numbered[int(number)] for number in re.findall(r"1 << (\d+)", text)}
    for module in design.modules:
        if not (wants := module.pointer):
            continue
        has = said.pointing.get(wants.sensor)
        if not has:
            yield f"nothing on {wants.sensor}"
            continue
        found = {
            "turn": (int(has["turn"]) * 90, wants.turn),
            "scrolling layers": (layers(has["scroll_layers"]), set(wants.scroll_layers)),
            "slow layers": (layers(has["slow_layers"]), set(wants.slow_layers)),
            "taps": (has["taps"], str(wants.taps).lower()),
            "supply": (has["on_battery"] == "true", design.firmware == "zmk"),
            **{name: (int(has[name]), getattr(wants, name)) for name in ("cpi", "speed", "scroll_step", "typing_ms")},
        }
        yield from (f"{module.id}: {name} {is_} instead of {wanted}" for name, (is_, wanted) in found.items() if is_ != wanted)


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
        needs = fitted[side].needs
        most = needs.dimmed.brightness if needs.dimmed else needs.brightness
        if said.leds.brightness > needs.brightness:
            yield f"{side}: up to {said.leds.brightness}, the supply is made for {needs.brightness}"
        if said.leds.dimmed > most:
            yield f"{side}: up to {said.leds.dimmed} beside a module that draws a lot, the supply is made for {most}"


def _none(what: str, wrong: Iterator[str], fine: str) -> Check:
    found = list(wrong)
    return Check(what, not found, "; ".join(found[:3]) or fine)

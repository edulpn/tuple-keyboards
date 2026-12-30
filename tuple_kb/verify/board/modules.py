"""The modules' own boards: KiCad's rules, what fits, and a connector the cable reaches with the signals the module needs."""
import math
import re
from collections.abc import Iterator
from itertools import combinations

from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

from tuple_kb.build import half_board
from tuple_kb.build.case import outlines, sizes
from tuple_kb.build.module_board import lay_out, on_boards
from tuple_kb.core import schematic, straps
from tuple_kb.core import values as v
from tuple_kb.core.board import Board, Placed, Text
from tuple_kb.core.check import Check
from tuple_kb.core.footprints import PORT_LEGS, PORT_MODULE, PORT_MODULE_ABOVE
from tuple_kb.core.plugin import Plugin
from tuple_kb.core.resolver import Design
from tuple_kb.core.signals import Signal as S
from tuple_kb.verify.board import contacts, fit, port
from tuple_kb.verify.board.numbers import part_numbers
from tuple_kb.verify.board.prints import BESIDE
from tuple_kb.verify.board.rules import by_kicad

# for 400 kHz: strong enough for an edge of 300 ns with 60 pF on the line, and weak enough for a chip that sinks 3 mA to 0.4 V
I2C_OHMS = (3.4 - 0.4) / 3e-3, 300e-9 / (0.8473 * v.MODULE_LINE_FARADS)
CLOSE = 1.0                             # mm between a part's own pads: with more, it shows which are a pair
BY_HAND = 0.55                          # mm of bare board from a pin's joint to the connector's legs and pads, so that solder stays apart
NEARER = 0.2                            # mm: how much further from a value the next part has to be
MOUTH = {PORT_MODULE: (90, "right"), PORT_MODULE_ABOVE: (-90, "left")}       # how each is turned, and where its cable comes from


def checks(design: Design) -> Iterator[Check]:
    for module in on_boards([design]):
        for found in of(module, lay_out(module)):
            yield Check(f"{module.id}: {found.what}", found.ok, found.found)
        if module.body and not module.body.cable:
            found = _cable(design, module)
            yield Check(f"{module.id}: {found.what}", found.ok, found.found)


def _cable(design: Design, module: Plugin) -> Check:
    bay, _, _ = outlines.bay_middle(design)
    half = next(part for part in half_board.lay_out(design).parts if part.ref == "module-connector")
    own = next(part for part in lay_out(module).parts if part.footprint in MOUTH)
    return port.cable(half.at[0] - bay, own.at[0], sizes.TOP + module.body.board - sizes.BOARD)


def of(module: Plugin, board: Board) -> Iterator[Check]:
    passes, poured = by_kicad(board)
    yield from passes
    yield from fit.parts(board)
    yield fit.screws(module.carrier.screws, board, poured)
    connector = next(part for part in board.parts if part.footprint in MOUTH)
    turn, side = MOUTH[connector.footprint]
    yield Check(f"its connector on the middle line, open to the {side}", connector.at[1] == 0 and connector.turn == turn,
                f"{connector.at[1]:g} mm from it, turned by {connector.turn:g} degrees")
    has = {str(net) for name, net in connector.nets.items() if net == schematic.MODULE_PORT.get(name)}
    needs = {schematic.GND, *module.needs.current_ma, *(str(signal) for signal in module.needs.signals)}
    yield Check("its connector has the signals and the supply it needs, each on its own contact",
                has == needs and len(connector.nets) == len(needs), ", ".join(sorted(has)) or "none")
    yield from port.module(board, connector, bool(module.needs.i2c))
    if module.encoder:
        high = {str(net) for part in board.parts if "pull-up" in part.ref and "3V3" in part.nets.values() for net in part.nets.values()}
        loose = {str(module.encoder.a), str(module.encoder.b)} - high
        yield Check("the knob's lines rest high by themselves", not loose, ", ".join(sorted(loose)) or "a pull-up on each")
    yield Check("it says what it is, whatever the controller's pull-ups", *_told(module, board))
    yield Check("its parts' contacts meet their nets", *_met(module, board))
    yield solderable(board, connector)
    astray = [text.text for text in board.texts if not _beside_its_pad(text, board)]
    yield Check("pads' names beside their pads", not astray, ", ".join(astray) or "all of them")
    lying = [f"{one.ref} and {other.ref}" for one, other in combinations(board.parts, 2) if not _seen_apart(one, other)]
    yield Check("small parts side by side show which way they lie", not lying, "; ".join(lying) or "a line between those that are close")
    misfed = _fed(module, board)
    yield Check("each regulator gives what its line is called", not misfed, "; ".join(misfed) or "those that it has")
    yield part_numbers({place.part for place in module.carrier.parts.values()})
    slow = [f"{ref}: {place.part.title}" for ref, place in module.carrier.parts.items()
            if set(place.nets.values()) & {S.SDA, S.SCL} and place.part.id.startswith("resistor")
            and not I2C_OHMS[0] <= place.part.value <= I2C_OHMS[1]]
    yield Check("I2C's pull-ups are right for its speed", not slow, "; ".join(slow) or f"{I2C_OHMS[0]:.0f} to {I2C_OHMS[1]:.0f} ohm")
    values = {ref: value for ref, place in module.carrier.parts.items() if (value := _value(place.part.title))}
    unnamed = [f"{ref}, {value}" for ref, value in values.items() if not _has_its_value(ref, values, board)]
    yield Check("resistors', capacitors' and regulators' values beside them", not unnamed, "; ".join(unnamed) or f"{len(values)} parts")


def solderable(board: Board, connector: Placed) -> Check:
    pins = [(part, pad) for part in board.parts for pad in part.footprint.pads if pad.drill]
    metal = connector.move(unary_union([box(*PORT_LEGS), *(pad.shape() for pad in connector.footprint.pads)]))
    gap, nearest = min(((part.move(pad.shape()).distance(metal), part.ref) for part, pad in pins), default=(math.inf, "no pins"))
    return Check("pins to solder clear of the connector's contacts", gap >= BY_HAND, f"{gap:.2f} mm, {nearest}" if pins else nearest)


def _told(module: Plugin, board: Board) -> tuple[bool, str]:
    """The firmware pulls MISO and CS up and down, and sees which way they go. What holds one has to win against that by far, and a module
    whose sensor is asked instead may only hold CS high. Lines that a resistor joins to these are left alone meanwhile."""
    lowest, highest = min(v.PIN_READS_LOW / v.LOGIC_VOLTS[1], v.NRF_READS[0]), max(v.PIN_READS_HIGH / v.LOGIC_VOLTS[0], v.NRF_READS[1])
    wrong, said = [], []
    try:
        straps.of(module)
    except ValueError as error:
        return False, str(error)
    for ref, place in module.carrier.parts.items():
        ends = {str(net) for net in place.nets.values()}
        lines, rails = ends & {*straps.LINES}, ends & {schematic.GND, "3V3"}
        if not lines or ref == "connector":
            continue
        if ref.startswith("strap-"):
            share = place.part.value / (place.part.value + v.PULL_OHMS[0])
            said.append(f"{min(lines)} at {share:.0%} of the supply from {min(rails)}")
            if share > min(lowest, 1 - highest):
                wrong.append(f"{ref} is too weak: {said[-1]}")
            continue
        is_resistor, is_sensor = place.part.id.startswith("resistor-"), module.pointer and len(ends) > 2
        if not is_sensor and not (is_resistor and (not rails or ends == {S.MODULE_CS, "3V3"})):
            wrong.append(f"{ref} is on {min(lines)}, which says what a module is")
    return not wrong, "; ".join(wrong or said) or "by its sensor"


def _met(module: Plugin, board: Board) -> tuple[bool, str]:
    wanted = contacts.MODULES.get(module.id)
    if wanted is None:
        return False, "not written down in contacts.MODULES"
    hole = contacts.MODULE_HOLES.get(module.id, 0.0)
    wrong = [f"{net} at {at[0]:g}, {at[1]:g}" for net, at in wanted
             if not any(net == str(here) and part.move(pad.shape()).contains(Point(at))
                        and (not pad.drill or pad.takes(part.back(at), hole)) for part, pad, here in board.pads())]
    return not wrong, "; ".join(wrong) or f"{len(wanted)} contacts"


def _fed(module: Plugin, board: Board) -> list[str]:
    """Regulators whose line isn't called by the voltage that they give."""
    gives = {ref: place.part for ref, place in module.carrier.parts.items() if "regulator" in place.part.title}
    nets = {part.ref: str(part.nets["2"]) for part in board.parts if part.ref in gives}
    return [f"{gives[ref].title} on {net}" for ref, net in nets.items() if net != f"{gives[ref].value:.1f}".replace(".", "V")]


def _value(title: str) -> str:
    """As it is printed: 4.7 µF is 4u7, and a regulator for 1.8 V is 1V8."""
    if volts := re.match(r"(\d)\.(\d) V regulator", title):
        return f"{volts[1]}V{volts[2]}"
    found = re.match(r"([\d.]+) (nF|µF|Ω|kΩ) ", title)
    if not found:
        return ""
    number, unit = float(found[1]), {"nF": "n", "µF": "u", "Ω": "", "kΩ": "k"}[found[2]]
    whole, rest = f"{number:g}".split(".") if number % 1 else (f"{number:g}", "")
    return f"{whole}{unit}{rest}"


def _has_its_value(ref: str, values: dict[str, str], board: Board) -> bool:
    """On its own face, close to it, and clearly nearer to it, from the middle of the word, than to any part with another value."""
    shapes = {part.ref: unary_union([part.move(pad.shape()) for pad in part.footprint.pads]) for part in board.parts}
    face = {"up": "F", "down": "B"}[next(part for part in board.parts if part.ref == ref).footprint.bodies[0][1]]
    others = [shapes[other] for other, value in values.items() if value != values[ref]]
    return any(text.text == values[ref] and text.face == face and text.shape().distance(shapes[ref]) <= BESIDE
               and all(Point(text.at).distance(shapes[ref]) + NEARER < Point(text.at).distance(other) for other in others)
               for text in board.texts)


def _seen_apart(one: Placed, other: Placed) -> bool:
    """Two parts with two pads each, so near that a pad could be taken for the other part's: a printed line has to run between them."""
    if any(len(part.footprint.pads) != 2 for part in (one, other)) or one.footprint.pads[0].faces != other.footprint.pads[0].faces:
        return True
    pads = [[part.move(pad.shape()) for pad in part.footprint.pads] for part in (one, other)]
    own = min(a.distance(b) for a, b in pads)
    if own > CLOSE:
        return True
    lines = [LineString([part.point(at) for at in line]) for part in (one, other) for _, line in part.footprint.marks]
    return all(a.distance(b) >= own or any(line.intersects(LineString([a.centroid, b.centroid])) for line in lines)
               for a in pads[0] for b in pads[1])


def _beside_its_pad(text: Text, board: Board) -> bool:
    """A print that is a pad's name has to be nearer to that pad than to the others of its part."""
    for part in board.parts:
        away = {pad.name: text.shape().distance(part.move(pad.shape())) for pad in part.footprint.pads if pad.name}
        if text.text in away:
            return min(away, key=away.__getitem__) == text.text
    return True

"""The modules' own boards: KiCad's rules, what fits, and a connector the cable reaches with the signals the module needs."""
from collections.abc import Iterator

from shapely.geometry import Point

from tuple_kb.build.module_board import lay_out, on_boards
from tuple_kb.core import schematic
from tuple_kb.core.board import Board, Text
from tuple_kb.core.check import Check
from tuple_kb.core.footprints import VIK_MODULE, VIK_MODULE_ABOVE
from tuple_kb.core.plugin import Plugin
from tuple_kb.core.resolver import Design
from tuple_kb.verify.board import contacts, fit
from tuple_kb.verify.board.rules import by_kicad

MOUTH = {VIK_MODULE: (90, "right"), VIK_MODULE_ABOVE: (-90, "left")}       # how each is turned, and where its cable comes from
CARRIES = schematic.MODULE["module-connector"]     # the half's connector: the same names, whichever way the cable bends


def checks(design: Design) -> Iterator[Check]:
    for module in on_boards([design]):
        for found in of(module, lay_out(module)):
            yield Check(f"{module.id}: {found.what}", found.ok, found.found)


def of(module: Plugin, board: Board) -> Iterator[Check]:
    passes, poured = by_kicad(board)
    yield passes
    yield from fit.parts(board)
    yield fit.screws(module.carrier.screws, board, poured)
    connector = next(part for part in board.parts if part.footprint in MOUTH)
    turn, side = MOUTH[connector.footprint]
    yield Check(f"its connector on the middle line, open to the {side}", connector.at[1] == 0 and connector.turn == turn,
                f"{connector.at[1]:g} mm from it, turned by {connector.turn:g} degrees")
    has = {str(net) for name, net in connector.nets.items() if net == CARRIES[name]}
    needs = {schematic.GND, *module.needs.current_ma, *(str(signal) for signal in module.needs.signals)}
    yield Check("its connector has the signals and the supply it needs, each on its own contact",
                has == needs and len(connector.nets) == len(needs), ", ".join(sorted(has)) or "none")
    yield Check("its parts' contacts meet their nets", *_met(module, board))
    astray = [text.text for text in board.texts if not _beside_its_pad(text, board)]
    yield Check("pads' names beside their pads", not astray, ", ".join(astray) or "all of them")


def _met(module: Plugin, board: Board) -> tuple[bool, str]:
    wanted = contacts.MODULES.get(module.id)
    if wanted is None:
        return False, "not written down in contacts.MODULES"
    pads = [(part.move(pad.shape()), str(net)) for part, pad, net in board.pads()]
    wrong = [f"{net} at {at[0]:g}, {at[1]:g}" for net, at in wanted
             if not any(net == here and shape.contains(Point(at)) for shape, here in pads)]
    return not wrong, "; ".join(wrong) or f"{len(wanted)} contacts"


def _beside_its_pad(text: Text, board: Board) -> bool:
    """A print that is a pad's name has to be nearer to that pad than to the others of its part."""
    for part in board.parts:
        away = {pad.name: text.shape().distance(part.move(pad.shape())) for pad in part.footprint.pads if pad.name}
        if text.text in away:
            return min(away, key=away.__getitem__) == text.text
    return True

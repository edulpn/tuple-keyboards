"""The modules' own boards: KiCad's rules, what fits, and a connector the cable reaches with the signals the module needs."""
from collections.abc import Iterator

from tuple_kb.build.module_board import lay_out, on_boards
from tuple_kb.core.board import Board
from tuple_kb.core.check import Check
from tuple_kb.core.footprints import VIK_MODULE
from tuple_kb.core.plugin import Plugin
from tuple_kb.core.resolver import Design
from tuple_kb.verify.board import fit
from tuple_kb.verify.board.rules import by_kicad

SUPPLIES = {"GND", "3V3", "5V"}


def checks(design: Design) -> Iterator[Check]:
    for module in on_boards(design):
        for found in of(module, lay_out(module)):
            yield Check(f"{module.id}: {found.what}", found.ok, found.found)


def of(module: Plugin, board: Board) -> Iterator[Check]:
    yield by_kicad(board)[0]
    yield from fit.parts(board)
    connector = next(part for part in board.parts if part.footprint is VIK_MODULE)
    yield Check("its connector on the middle line, open to the right", connector.at[1] == 0 and connector.turn == 90,
                f"{connector.at[1]:g} mm from it, turned by {connector.turn:g} degrees")
    has, needs = {str(net) for net in connector.nets.values()} - SUPPLIES, {str(signal) for signal in module.needs.signals}
    yield Check("its connector has the signals it needs", has == needs, ", ".join(sorted(has)) or "none")

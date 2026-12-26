"""A design's boards: the half board put together as it will be, and as copper; then its modules' own."""
from collections.abc import Iterator

from tuple_kb.build.half_board import lay_out
from tuple_kb.core.check import Check
from tuple_kb.core.resolver import Design
from tuple_kb.verify.board import as_built, copper, modules, prints, vik


def checks(design: Design) -> Iterator[Check]:
    yield from as_built.checks(design)
    board = lay_out(design)
    yield from prints.checks(board)
    yield from vik.keyboard(board, next(part for part in board.parts if part.ref == "module-connector"))
    yield from copper.checks(design)
    yield from modules.checks(design)

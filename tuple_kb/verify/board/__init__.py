"""The half board of a design: put together as it will be, and as copper."""
from collections.abc import Iterator

from tuple_kb.build.half_board import lay_out
from tuple_kb.core.check import Check
from tuple_kb.core.resolver import Design
from tuple_kb.verify.board import as_built, copper, prints


def checks(design: Design) -> Iterator[Check]:
    yield from as_built.checks(design)
    yield from prints.checks(lay_out(design))
    yield from copper.checks(design)

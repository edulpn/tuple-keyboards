"""The checks, each a function of a design. See docs/checks.md."""
from collections.abc import Callable, Iterator, Mapping

from tuple_kb.core.check import Check
from tuple_kb.core.resolver import Design
from tuple_kb.verify import board, case, circuits, firmware

SUITES: Mapping[str, Callable[[Design], Iterator[Check]]] = {"circuit": circuits.checks, "board": board.checks,
                                                                "firmware": firmware.checks,
                                                                "case": case.checks}

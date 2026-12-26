"""The circuit simulation: the link between the halves, and the LEDs."""
from collections.abc import Iterator

from tuple_kb.core.check import Check
from tuple_kb.core.resolver import Design
from tuple_kb.verify.circuits import leds, link


def checks(design: Design) -> Iterator[Check]:
    yield from link.checks(design)
    yield from leds.checks(design)

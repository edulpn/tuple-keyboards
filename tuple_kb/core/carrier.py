"""A module's own small board, as data: a plugin brings one, and the platform builds and checks it like a half board.

Seen from above on the lhs, in mm from the middle of the bay; on the rhs it goes in turned by half a turn, as the half's
connector is there. So its own connector is on the middle line, y = 0: under the board with its mouth to the right, like the
half's, or on top of a board that hangs in the half board's opening, with its mouth to the left.
Parts on face B are given as seen from above too.
"""
from collections.abc import Mapping
from dataclasses import dataclass

from tuple_kb.core.board import Drawing, Text, Wire
from tuple_kb.core.parts import Part


@dataclass(frozen=True)
class OnBoard:
    footprint: str                      # its id in `footprints`
    x: float
    y: float
    nets: Mapping[str, str]             # pad name: net
    part: Part
    turn: float = 0.0


@dataclass(frozen=True)
class Carrier:
    outline: tuple[float, float, float, float]      # x0, y0, x1, y1
    parts: Mapping[str, OnBoard]        # by reference
    wires: tuple[Wire, ...]
    texts: tuple[Text, ...] = ()
    drawings: tuple[Drawing, ...] = ()
    screws: tuple[tuple[float, float], ...] = ()    # M2, into the cover plate
    corner: float = 1.5                             # mm, the radius of its corners

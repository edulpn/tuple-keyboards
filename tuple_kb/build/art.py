"""The half board's pattern: empty tuples, wherever there is room for a whole one."""
import math
from collections.abc import Iterator

from shapely.geometry import LineString, MultiLineString, Point
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union
from shapely.prepared import prep

from tuple_kb.core.board import FACES, XY, Board, Drawing

WIDE = HIGH = 9.525                     # mm from one pair of parentheses to the next, half a key. Every other column is half of that higher
TALL, APART, BULGE = 2.4, 0.45, 0.55    # a parenthesis, how far its ends are from the pair's middle, and how far it curves out
LINE = 0.2
START = (0.5, -3.0)                     # where one of them is: Tuple58 has room for the most of them with this
EDGE, ROOM, VIA_ROOM = 1.0, 0.5, 0.25   # to the board's edge, to everything else, and to a via


def pattern(board: Board) -> tuple[Drawing, ...]:
    return tuple(Drawing("pattern", tuple(_lines(_free(board, face), face)), (0.0, 0.0), face, LINE) for face in FACES)


def _free(board: Board, face: str) -> BaseGeometry:
    """Clear of every part, whichever half the board is."""
    taken = [shape for part in board.parts for shape in (*part.bodies("up"), *part.bodies("down"))]
    taken += [part.move(pad.shape()) for part in board.parts for pad in part.footprint.pads]
    taken += [part.move(hole.shape()) for part in board.parts for hole in part.footprint.holes]
    taken += [part.move(LineString(line)) for part in board.parts for on, line in part.footprint.marks if on == face]
    taken += [area.shape for area in board.areas if area.net is None and not area.tracks]
    taken += [printed.shape() for printed in (*board.texts, *board.drawings) if printed.face == face]
    vias = [Point(via.at).buffer(via.size / 2 + VIA_ROOM) for via in board.vias]
    return board.whole().buffer(-EDGE).difference(unary_union(taken).buffer(ROOM)).difference(unary_union(vias))


def _lines(free: BaseGeometry, face: str) -> Iterator[tuple[XY, XY]]:
    """As seen on the face, as a drawing's are."""
    side, room = 1 if face == "F" else -1, prep(free)
    for pair in _pairs(*free.bounds):
        if room.contains(pair.convex_hull):     # nothing between them either: the tuple is empty
            for curve in pair.geoms:
                points = [(round(side * x, 3), round(y, 3)) for x, y in curve.coords]
                yield from zip(points, points[1:], strict=False)


def _pairs(x0: float, y0: float, x1: float, y1: float) -> Iterator[MultiLineString]:
    heights = [TALL * (step / 6 - 0.5) for step in range(7)]
    for column in range(math.floor(x0 / WIDE), math.ceil(x1 / WIDE) + 1):
        for row in range(math.floor(y0 / HIGH) - 1, math.ceil(y1 / HIGH) + 1):
            x, y = START[0] + column * WIDE, START[1] + (row + column % 2 / 2) * HIGH
            yield MultiLineString([[(x + way * (APART + BULGE * (1 - (2 * up / TALL) ** 2)), y + up) for up in heights] for way in (-1, 1)])

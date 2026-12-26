"""What fits beside what: parts on one side of the board, the screws' heads, the board's edge and the radio's antenna."""
from collections.abc import Iterator
from itertools import combinations

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from tuple_kb.build.half_board import SCREW_ROOM, antenna
from tuple_kb.core.board import Area, Board
from tuple_kb.core.check import Check, at_most
from tuple_kb.core.resolver import Design

TOUCHING = 0.01                         # mm2: less than this is rounding
AT_THE_EDGE = ("link-jack", "battery-switch")   # they are reached from outside the case
ANTENNA_COPPER = 12.0                   # % of the area round the antenna: the tracks from the pins there, and nothing broad


def checks(design: Design, board: Board, poured: list[Area]) -> Iterator[Check]:
    parts = [(part.ref, side, body) for part in board.parts for side in ("up", "down") for body in part.bodies(side)]
    overlaps = [f"{a} and {b}" for (a, side_a, one), (b, side_b, other) in combinations(parts, 2)
                if side_a == side_b and a != b and one.intersection(other).area > TOUCHING]
    yield _none("parts apart from each other", overlaps)
    yield _none("parts inside the board's edge", [ref for ref, _, body in parts if ref not in AT_THE_EDGE
                                                  and body.difference(board.outline).area > TOUCHING])
    yield _none("screw heads clear of parts and copper", list(_under_screws(design, board, poured)))
    yield from _antenna(antenna(design), board, poured)


def _none(what: str, faults: list[str]) -> Check:
    return Check(what, not faults, "; ".join(faults[:3]) or "nothing in the way")


def _under_screws(design: Design, board: Board, poured: list[Area]) -> Iterator[str]:
    """On either face, as the head is on one and the plate's insert on the other."""
    things = [(part.ref, body) for part in board.parts for side in ("up", "down") for body in part.bodies(side)]
    things += [(f"a pad of {part.ref}", part.move(pad.shape())) for part, pad, _ in board.pads()]
    things += [(f"a track of {net}", shape) for net, shape in _lines(board)]
    things += [(f"the pour of {area.net}", area.shape) for area in poured]
    for x, y in design.keyboard.screws:
        head = Point(x, y).buffer(SCREW_ROOM - 0.01)
        yield from (f"{what} at the screw {x:.1f}, {y:.1f}" for what, shape in things if shape.intersects(head))


def _antenna(room: Polygon, board: Board, poured: list[Area]) -> Iterator[Check]:
    ground = sum(area.shape.intersection(room).area for area in poured)
    yield Check("no ground round the antenna", ground < TOUCHING, f"{ground:.2f} mm2")
    copper = unary_union([shape for _, shape in _lines(board)]).intersection(room).area
    yield at_most("tracks round the antenna", 100 * copper / room.area, ANTENNA_COPPER, "% of the area", 1)


def _lines(board: Board) -> list[tuple[str, Polygon]]:
    return [*((track.net, LineString(track.points).buffer(track.width / 2)) for track in board.tracks),
            *((via.net, Point(via.at).buffer(via.size / 2)) for via in board.vias)]

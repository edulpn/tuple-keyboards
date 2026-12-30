"""What fits beside what: parts on one side of the board, the screws' heads, the board's edge and the radio's antenna."""
from collections.abc import Iterable, Iterator
from itertools import combinations

from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from tuple_kb.build.half_board import SCREW_ROOM, antenna
from tuple_kb.core.board import Area, Board
from tuple_kb.core.check import Check, at_most
from tuple_kb.core.resolver import Design

TOUCHING = 0.01                         # mm2: less than this is rounding
AT_THE_EDGE = ("link-jack", "battery-switch")   # they are reached from outside the case
OVER_THE_CORNERS = {"toggle-mts-102": 1.5}      # mm: their bodies stand above the half board too, which the case's checks look at
TO_THE_EDGE = 0.3                       # mm from copper; JLCPCB asks for 0.2
JOINT = 0.35                            # mm: a wider plated hole takes a pin, a narrower one is a via
SIDEWAYS = 0.25                         # mm a cable's two ends may be apart sideways
ANTENNA_COPPER = 12.0                   # % of the area round the antenna: the tracks from the pins there, and nothing broad


def checks(design: Design, board: Board, poured: list[Area]) -> Iterator[Check]:
    yield from parts(board)
    yield _none("module connector on the bay's middle line", list(_off_the_middle(design)))
    yield screws(design.keyboard.screws, board, poured)
    yield from _antenna(antenna(design), board, poured)


def parts(board: Board) -> Iterator[Check]:
    bodies = [(part.ref, side, body) for part in board.parts for side in ("up", "down") for body in part.bodies(side)]
    overlaps = [f"{a} and {b}" for (a, side_a, one), (b, side_b, other) in combinations(bodies, 2)
                if side_a == side_b and a != b and one.intersection(other).area > TOUCHING]
    yield _none("parts apart from each other", overlaps)
    joints = [(part.ref, part.move(pad.shape())) for part, pad, _ in board.pads() if pad.drill and pad.drill[0] > JOINT]
    yield _none("no part over another one's joints", [f"{a} on {b}" for a, _, body in bodies for b, joint in joints
                                                     if a != b and body.intersects(joint)])
    yield _none("parts inside the board's edge", [ref for ref, _, body in bodies if ref not in AT_THE_EDGE
                                                  and body.difference(_carries(board, ref)).area > TOUCHING])
    inside = board.whole().buffer(TOUCHING - TO_THE_EDGE)
    yield _none("tracks clear of the board's edge and openings", [f"a track of {net}" for net, shape in _lines(board)
                                                                  if not inside.contains(shape)])


def _carries(board: Board, ref: str) -> BaseGeometry:
    """Where a part may be: over the board, and some also over its rounded corners."""
    over = next((OVER_THE_CORNERS.get(part.footprint.id, 0.0) for part in board.parts if part.ref == ref), 0.0)
    return board.whole().buffer(over).intersection(box(*board.whole().bounds))


def _none(what: str, faults: list[str]) -> Check:
    return Check(what, not faults, "; ".join(faults[:3]) or "nothing in the way")


def _off_the_middle(design: Design) -> Iterator[str]:
    """A module is turned by half a turn on the rhs, as its connector is there. Only on the middle line is the module's
    connector still in line with the half's, which a flat cable needs."""
    for name, bay in design.keyboard.bays.items():
        off = design.keyboard.places["module-connector"].y - (bay.box.y0 + bay.box.y1) / 2
        if abs(off) > SIDEWAYS:
            yield f"{off:+.1f} mm from it in bay '{name}'"


def screws(at: Iterable[tuple[float, float]], board: Board, poured: list[Area]) -> Check:
    return _none("screw heads clear of parts and copper", list(_under_screws(at, board, poured)))


def _under_screws(at: Iterable[tuple[float, float]], board: Board, poured: list[Area]) -> Iterator[str]:
    """On either face, as the head is on one and the plate's insert on the other."""
    things = [(part.ref, body) for part in board.parts for side in ("up", "down") for body in part.bodies(side)]
    things += [(f"a pad of {part.ref}", part.move(pad.shape())) for part, pad, _ in board.pads()]
    things += [(f"a track of {net}", shape) for net, shape in _lines(board)]
    things += [(f"the pour of {area.net}", area.shape) for area in poured]
    for x, y in at:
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

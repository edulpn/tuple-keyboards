"""Whether a half stands firmly on its feet."""
from collections.abc import Iterable, Iterator
from dataclasses import replace
from itertools import pairwise
from math import hypot

from shapely.geometry import MultiPoint, Point, Polygon, box

from tuple_kb.backends import cad
from tuple_kb.build import case, half_board
from tuple_kb.build.case import outlines
from tuple_kb.build.case.outlines import FAR
from tuple_kb.build.case.sizes import BOARD, FLOOR, FOOT, FOOT_RING, HEAD, PLATE, RESET, TOP
from tuple_kb.build.case.tub import bed
from tuple_kb.core.check import Check
from tuple_kb.core.geometry import box_shape, key_shape
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import XY, XYZ, Prism, Solid, Step

FOOT_IN = 1.0                           # mm from a foot to the floor's edge
FIRM = 10.0                             # N: a key is down after 0.6, and a finger that hits the end of its way does about 3
KEY, KEYCAP = 5.0, 18.0                 # grams of a switch and its keycap; mm from the board to the keycap's top
PRINTED, FR4 = 1.07e-3, 1.85e-3         # grams per mm3: ASA, the board
INFILL, SKIN = 0.1, 1.0                 # how much of a thick part a slicer fills at least, and what is solid round that
G = 9.81e-3                             # newtons per gram


def checks(design: Design, printed: Iterable[cad.Body]) -> Iterator[Check]:
    """A module, the controller and a battery only make a half heavier, so they are left out."""
    yield room_for_feet(design)
    tent, board = case.tent(design), half_board.outline(design)
    keys = [key_shape(key, design.pitch) for key in design.keyboard.keys]
    weights = [(board.area * BOARD * FR4, *tent.on_desk(*board.centroid.coords[0], -BOARD / 2)[:2])]
    weights += [(KEY, *tent.on_desk(*key.centroid.coords[0], PLATE)[:2]) for key in keys]
    for body in printed:
        middle = cad.on_desk(body, tent).Center()
        weights.append((body.Volume() * PRINTED, middle.x, middle.y))
    loose = cad.build(_inside_the_bed(design))
    middle = cad.on_desk(loose, tent).Center()
    weights.append((-loose.Volume() * PRINTED * (1 - INFILL), middle.x, middle.y))
    pressed = [tent.on_desk(x, y, KEYCAP) for key in keys for x, y in key.exterior.coords]
    pressed += [tent.on_desk(x, y, TOP) for bay in design.keyboard.bays.values() for x, y in box_shape(bay.box).exterior.coords]
    yield firm([tent.floor(*at) for at in design.keyboard.case.feet], weights, pressed)


def _inside_the_bed(design: Design) -> Solid:
    whole, desk = bed(design), Prism(box(-FAR, -FAR, FAR, FAR), FLOOR, FAR, on_desk=True)
    core = replace(whole, shape=whole.shape.buffer(-SKIN), z1=whole.z1 - SKIN)
    return Solid("inside the bed", (Step("add", (core,)),), case.tent(design)).keep(desk)


def room_for_feet(design: Design) -> Check:
    floor, reset = outlines.outer(design).buffer(-FOOT_IN), design.keyboard.places["reset-button"]
    holes = [*(Point(at).buffer(HEAD) for at in case.screws(design)), Point(reset.x, reset.y).buffer(RESET)]
    feet = {at: Point(at).buffer(FOOT + FOOT_RING[0]) for at in design.keyboard.case.feet}
    cramped = [f"{x:g}, {y:g}" for (x, y), foot in feet.items() if not foot.within(floor) or any(map(foot.intersects, holes))]
    return Check("its feet have room on the floor", not cramped,
                 ", ".join(cramped) or f"{len(feet)}, clear of the edge, the screws and the reset hole")


def firm(feet: list[XY], weights: list[tuple[float, float, float]], pressed: list[XYZ]) -> Check:
    """Pressed straight down at any of the places, on the desk's x and y, it stays on all the feet round it."""
    total = sum(weight for weight, _, _ in weights)
    middle = Point(*(sum(weight * at[i] for weight, *at in weights) / total for i in (0, 1)))
    stand = MultiPoint(feet).convex_hull
    least = min(_tips(stand, middle, (x, y)) for x, y, _ in pressed) * total * G if stand.contains(middle) else 0.0
    return Check(f"pressed with {FIRM:g} N anywhere, it doesn't tip", least >= FIRM, f"{min(least, 99):.0f} N, at {total:.0f} g")


def _tips(stand: Polygon, middle: Point, at: XY) -> float:
    """The push there that lifts it over an edge of the stand, in times its own weight."""
    least = float("inf")
    for (ax, ay), (bx, by) in pairwise(stand.exterior.coords):
        inside, beyond = (((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / hypot(bx - ax, by - ay) for x, y in ((middle.x, middle.y), at))
        if inside * beyond < 0:
            least = min(least, abs(inside / beyond))
    return least

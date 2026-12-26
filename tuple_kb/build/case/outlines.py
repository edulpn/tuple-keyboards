"""The case's flat shapes, from the half board's outline."""
import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from tuple_kb.build.case import sizes as s
from tuple_kb.build.half_board import lay_out
from tuple_kb.core.geometry import key_shape
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import XY, Tent

FAR = 500.0
BEYOND = 20.0                                   # how far the lid's slope runs on over the keys, where it has none


def tent(design: Design) -> Tent:
    return Tent(design.keyboard.case.tent, outer(design).bounds[0], -s.UNDER_BOARD - s.FLOOR)


def edge(design: Design) -> Polygon:
    """The plate's, if it went all the way round."""
    return clean(lay_out(design).outline.buffer(s.BOARD_IN))


def inside(design: Design) -> Polygon:
    return clean(edge(design).buffer(s.FLOAT))


def outer(design: Design) -> Polygon:
    r = s.BEVEL + 0.5                           # rounder than the bevel is wide, so that its top doesn't fold over
    return clean(edge(design).buffer(s.FLOAT + s.WALL).buffer(-r).buffer(r))


def without_plate(design: Design) -> Polygon:
    """The bay, the controller and everything beside them, under the lid."""
    return box(design.keyboard.case.plate_ends, bay_middle(design)[2] - s.FIT, FAR, FAR)


def bay_middle(design: Design) -> tuple[float, float, float]:
    """x and y of the bay's middle, and y of its front."""
    bay = next(iter(design.keyboard.bays.values())).box
    return (bay.x0 + bay.x1) / 2, (bay.y0 + bay.y1) / 2, bay.y0


def plate_edge(design: Design) -> Polygon:
    """The plate as it is, up to the lid."""
    whole = edge(design).difference(without_plate(design))
    return clean(whole.buffer(-s.THIN / 2).buffer(s.THIN / 2))


def lid_strip(design: Design) -> Polygon:
    """The lid's top without the tabs for its screws: to just past the board's edge."""
    left = design.keyboard.case.plate_ends + s.FLOAT
    return edge(design).buffer(0.5 - s.BOARD_IN).intersection(box(left, bay_middle(design)[2] - s.FIT, FAR, FAR))


def lid_top(design: Design) -> Polygon:
    """The lid's top with its tabs for the screws, and on over the keys, where it is cut off straight."""
    case = design.keyboard.case
    left = case.plate_ends + s.FLOAT
    strip = lid_strip(design)
    _, y0, _, y1 = strip.bounds
    tabs = [Point(at).buffer(s.LID_TAB) for at in case.lid_screws]
    r = s.LID_SLOPE + 1.0                             # rounder than the slope is wide, so that its bottom doesn't fold over
    lid = unary_union([strip, *tabs, box(left - BEYOND, y0, left + 1, y1)]).buffer(1).buffer(-1 - r).buffer(r)
    return lid.union(box(left - BEYOND - 1, y0, left - BEYOND + 2 * r, y1)).simplify(0.005)


def lid_bottom(design: Design) -> Polygon:
    return inset(lid_top(design), s.LID_SLOPE)


def lid_side(design: Design, gap: float = 0.0) -> Polygon:
    """Where the lid ends towards the keys."""
    return box(design.keyboard.case.plate_ends + s.FLOAT - gap, -FAR, FAR, FAR)


def opening(design: Design) -> Polygon:
    """Round the keycaps, without slivers between keys at different angles, and what is under the lid."""
    keys = unary_union([key_shape(key, design.pitch) for key in design.keyboard.keys]).buffer(s.KEYS_GAP, join_style="mitre")
    lid = lid_bottom(design).buffer(0.01).intersection(lid_side(design))
    both = keys.union(lid).buffer(1).buffer(-2).buffer(1)
    largest = max(getattr(both, "geoms", [both]), key=lambda shape: shape.area)     # not what is left round the lid's screws
    return clean(Polygon(largest.exterior))


def frame_screws(design: Design, keep_off: list[Polygon]) -> list[XY]:
    """Evenly round the frame, started where they stay furthest from what is in the way."""
    line = outer(design).buffer(-s.SCREW_IN).exterior
    rounds = [[line.interpolate((i + start) / s.SCREWS, normalized=True) for i in range(s.SCREWS)] for start in np.arange(0, 1, 0.02)]
    best = max(rounds, key=lambda points: min(point.distance(shape) for point in points for shape in keep_off))
    return [point.coords[0] for point in best]


def clean(shape: Polygon) -> Polygon:
    """Without the tiny edges that rounding leaves: they fold over when the shape is moved in, and slow the CAD down."""
    return shape.simplify(0.02)


def inset(shape: Polygon, by: float) -> Polygon:
    """Every edge moved in, with as many corners as before."""
    at = np.array(shape.exterior.coords)[:-1]
    if not shape.exterior.is_ccw:
        at = at[::-1]
    normals = [np.stack([-e[:, 1], e[:, 0]], 1) for e in (_unit(np.roll(at, -1, 0) - at), _unit(at - np.roll(at, 1, 0)))]
    middle = normals[0] + normals[1]
    moved = Polygon(at + by * 2 * middle / (middle ** 2).sum(1, keepdims=True))
    if not moved.is_valid:
        raise ValueError(f"the outline folds over when it is moved in by {by:g} mm")
    return moved


def _unit(vectors):
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

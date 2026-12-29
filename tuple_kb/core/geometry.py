"""Flat shapes in the lhs's frame, in mm."""
from collections.abc import Iterable, Iterator
from math import acos, degrees, hypot

from shapely import affinity
from shapely.geometry import Polygon, box

from tuple_kb.core.keyboard import Box, Key

XY = tuple[float, float]
SHARP, LEAST_CUT = 125.0, 1.0           # degrees: a corner with less is cut off; and mm: a cut nearer to it than that isn't worth it


def key_centre(key: Key, pitch: tuple[float, float]) -> tuple[float, float]:
    return key.x * pitch[0], key.y * pitch[1]


def key_shape(key: Key, pitch: tuple[float, float]) -> Polygon:
    """The area a key takes, up to halfway to its neighbours."""
    w, h = key.w * pitch[0] / 2, key.h * pitch[1] / 2
    turned = affinity.rotate(box(-w, -h, w, h), key.rot, origin=(0, 0))
    return affinity.translate(turned, *key_centre(key, pitch))


def box_shape(b: Box) -> Polygon:
    return box(b.x0, b.y0, b.x1, b.y1)


def outline_in_box(outline: Iterable[tuple[float, float]], b: Box) -> Polygon:
    """A module's outline, given from the middle of the box."""
    return affinity.translate(Polygon(tuple(outline)), (b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2)


def straight(shape: Polygon, most: float) -> Polygon:
    """Fewer, longer sides, all outside the shape: leaves out corner after corner, while the next one adds no more than so many mm2."""
    at, simpler = _corners(shape), True
    while simpler and len(at) > 4:
        ways = sorted((way for way in _simpler(at) if way[0] <= most), key=lambda way: way[0])
        simpler = next((after for _, after in ways if Polygon(after).is_valid), None)
        at = simpler or at
    return Polygon(at)


def _simpler(at: list[XY]) -> Iterator[tuple[float, list[XY]]]:
    """Every way to have one corner less, starting from a different corner each time, with the area it adds."""
    for i in range(len(at)):
        a, b, c, d, *others = at[i:] + at[:i]
        if _turn(a, b, c) <= 0:                         # inward, or none at all
            yield -_turn(a, b, c) / 2, [a, c, d, *others]
        elif meets := _run_on(a, b, c, d):
            yield _turn(b, meets, c) / 2, [a, meets, d, *others]


def _run_on(a: XY, b: XY, c: XY, d: XY) -> XY | None:
    """Where the sides before and after b-c meet, if both run on past it."""
    along, back = (b[0] - a[0], b[1] - a[1]), (c[0] - d[0], c[1] - d[1])
    across = along[0] * back[1] - along[1] * back[0]
    if across > -1e-9:                                  # they run apart
        return None
    far, other = (((c[0] - b[0]) * way[1] - (c[1] - b[1]) * way[0]) / across for way in (back, along))
    return (b[0] + far * along[0], b[1] + far * along[1]) if far > 0 and other > 0 else None


def corners_cut(shape: Polygon, by: float, keep: Polygon) -> Polygon:
    """Every sharp outward corner cut off flat, so far from it on both sides, or less if a side is short or `keep` is in the way."""
    at, out = _corners(shape), []
    for a, b, c in zip(at[-1:] + at[:-1], at, at[1:] + at[:1], strict=True):
        before, after = hypot(a[0] - b[0], a[1] - b[1]), hypot(c[0] - b[0], c[1] - b[1])
        angle = degrees(acos(((a[0] - b[0]) * (c[0] - b[0]) + (a[1] - b[1]) * (c[1] - b[1])) / before / after))
        near, cut = min(by, 0.45 * before, 0.45 * after), [b]
        while _turn(a, b, c) > 0 and angle <= SHARP and near > LEAST_CUT:
            ends = [(b[0] + (to[0] - b[0]) * near / far, b[1] + (to[1] - b[1]) * near / far) for to, far in ((a, before), (c, after))]
            if not Polygon([ends[0], b, ends[1]]).intersects(keep):
                cut = ends
                break
            near *= 0.9
        out += cut
    return Polygon(out)


def _corners(shape: Polygon) -> list[XY]:
    """Counter-clockwise."""
    at = list(shape.exterior.coords)[:-1]
    return at if shape.exterior.is_ccw else at[::-1]


def _turn(a: XY, b: XY, c: XY) -> float:
    """Twice the area of the three, above 0 where the way from a over b to c turns left: outward."""
    return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])

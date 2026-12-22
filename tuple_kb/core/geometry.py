"""Flat shapes in the lhs's frame, in mm."""
from collections.abc import Iterable

from shapely import affinity
from shapely.geometry import Polygon, box

from tuple_kb.core.keyboard import Box, Key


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
    """A module's outline, placed with its centre at the box's centre."""
    return affinity.translate(Polygon(tuple(outline)), (b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2)

"""A circuit board as data: outline, parts with their pads, tracks, vias and copper areas.

Everything is in the lhs's frame, seen from its top: x towards the other half, y away from you, in mm, angles
counter-clockwise. Face F is up on the lhs, face B is up on the rhs.
"""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

FACES = ("F", "B")
XY = tuple[float, float]


@dataclass(frozen=True)
class Pad:
    name: str                           # pads with one name are joined by the board, never by the part
    at: XY
    size: XY
    faces: str = "FB"
    drill: XY | None = None             # plated through; a slot when the two differ
    round: bool = False                 # rounded ends, a circle when both sizes are equal
    paste: bool = True                  # solder paste on it when the board is assembled by machine

    def shape(self) -> Polygon:
        return _oblong(self.at, self.size) if self.round else _box(self.at, self.size)

    def takes(self, at: Point, hole: float | XY, spare: float = 0.05) -> bool:
        """Whether a pin that is made for a hole so wide goes in here. Its hole is wider than the pin by more than twice `spare`. Or a flat
        pin that is so wide and so thick, with its corners."""
        pin = box(at.x - hole[0] / 2, at.y - hole[1] / 2, at.x + hole[0] / 2, at.y + hole[1] / 2) if isinstance(hole, tuple) \
            else at.buffer(hole / 2 - spare)
        return bool(self.drill) and _oblong(self.at, self.drill).buffer(0.01).contains(pin)


@dataclass(frozen=True)
class Hole:
    """An unplated hole, a slot, or a cutout with rounded corners."""
    at: XY
    size: XY
    turn: float = 0.0
    corner: float | None = None         # corner radius; fully rounded ends when left out

    def shape(self) -> Polygon:
        if self.corner is None:
            shape = _oblong((0, 0), self.size)
        else:
            shape = _box((0, 0), (self.size[0] - 2 * self.corner, self.size[1] - 2 * self.corner)).buffer(self.corner)
        return affinity.translate(affinity.rotate(shape, self.turn, origin=(0, 0)), *self.at)


@dataclass(frozen=True)
class Footprint:
    id: str
    pads: tuple[Pad, ...]
    holes: tuple[Hole, ...] = ()
    # what the part covers: (its box as x0, y0, x1, y1; "up" on the face that is up on its half, "down" on the other)
    bodies: tuple[tuple[tuple[float, float, float, float], str], ...] = ()
    clearance: float | None = None      # between its own pads, where they are closer than the board's rule
    marks: tuple[tuple[str, tuple[XY, ...]], ...] = ()      # printed lines that show which way round the part goes: (face, points)


@dataclass(frozen=True)
class Placed:
    ref: str
    footprint: Footprint
    at: XY
    turn: float
    nets: Mapping[str, str]             # pad name: net

    def move(self, shape):
        """From the footprint's frame to the board's."""
        return affinity.translate(affinity.rotate(shape, self.turn, origin=(0, 0)), *self.at)

    def back(self, at: XY) -> Point:
        """From the board's frame to the footprint's."""
        return affinity.rotate(Point(at[0] - self.at[0], at[1] - self.at[1]), -self.turn, origin=(0, 0))

    def bodies(self, side: str) -> list[Polygon]:
        """What it covers on this side, "up" or "down"."""
        return [self.move(box(*size)) for size, on in self.footprint.bodies if on == side]

    def point(self, at: XY) -> XY:
        p = self.move(Point(at))
        return round(p.x, 4), round(p.y, 4)


@dataclass(frozen=True)
class Track:
    net: str
    face: str
    width: float
    points: tuple[XY, ...]

    def shape(self) -> Polygon:
        return LineString(self.points).buffer(self.width / 2)


@dataclass(frozen=True)
class Via:
    net: str
    at: XY
    size: float = 0.6
    drill: float = 0.3


@dataclass(frozen=True)
class Wire:
    """A line of copper across both faces: the face it starts on, points, and every time it changes face, the new one.
    The change is a via at the last point before it."""
    net: str
    width: float
    path: tuple[str | XY, ...]

    def copper(self) -> tuple[list[Track], list[Via]]:
        tracks, vias, face, points = [], [], str(self.path[0]), []
        for step in (*self.path[1:], None):
            if isinstance(step, tuple):
                points.append(step)
                continue
            if len(points) > 1:
                tracks.append(Track(self.net, face, self.width, tuple(points)))
            if step:
                face, points = step, points[-1:]
                vias.append(Via(self.net, points[0]))
        return tracks, vias


@dataclass(frozen=True)
class Area:
    """A copper pour of one net, or with no net a region without pours and vias, and without tracks unless `tracks` lets them in."""
    net: str | None
    faces: str
    shape: Polygon
    tracks: bool = False


@dataclass(frozen=True)
class Text:
    text: str
    at: XY                              # its middle
    face: str                           # it reads the right way round on this face
    size: float = 1.0                   # mm, the height of a capital
    turn: float = 0.0
    bare: bool = False                  # bare copper instead of white print

    def shape(self) -> Polygon:
        """The box it takes, near enough."""
        return affinity.rotate(_box(self.at, (0.95 * self.size * len(self.text), self.size)), self.turn)


@dataclass(frozen=True)
class Drawing:
    """Printed lines, such as a logo. They are given as seen on the face they are on."""
    name: str
    lines: tuple[tuple[XY, XY], ...]    # from its middle
    at: XY
    face: str
    width: float

    def placed(self) -> tuple[tuple[XY, XY], ...]:
        side = 1 if self.face == "F" else -1
        return tuple(((self.at[0] + side * a, self.at[1] + b), (self.at[0] + side * c, self.at[1] + d)) for (a, b), (c, d) in self.lines)

    def shape(self) -> Polygon:
        """The box it takes."""
        return box(*unary_union([LineString(line).buffer(self.width / 2) for line in self.placed()]).bounds)


@dataclass(frozen=True)
class Board:
    name: str
    outline: Polygon
    parts: tuple[Placed, ...]
    holes: tuple[Hole, ...] = ()
    tracks: tuple[Track, ...] = ()
    vias: tuple[Via, ...] = ()
    areas: tuple[Area, ...] = ()
    texts: tuple[Text, ...] = ()
    drawings: tuple[Drawing, ...] = ()

    def whole(self) -> Polygon:
        """The board as it is cut, with its openings."""
        return self.outline.difference(unary_union([hole.shape() for hole in self.holes if hole.corner is not None]))

    def pads(self) -> Iterator[tuple[Placed, Pad, str | None]]:
        for part in self.parts:
            for pad in part.footprint.pads:
                yield part, pad, part.nets.get(pad.name)


def _box(at: XY, size: XY) -> Polygon:
    return box(at[0] - size[0] / 2, at[1] - size[1] / 2, at[0] + size[0] / 2, at[1] + size[1] / 2)


def _oblong(at: XY, size: XY) -> Polygon:
    (x, y), (w, h) = at, size
    r = min(w, h) / 2
    return LineString([(x - w / 2 + r, y - h / 2 + r), (x + w / 2 - r, y + h / 2 - r)]).buffer(r) if w != h else Point(x, y).buffer(r)

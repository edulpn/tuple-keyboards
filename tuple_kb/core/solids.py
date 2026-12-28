"""Printed parts as plain shapes, which `backends/cad` turns into CAD.

In mm, in the frame of the half: x and y as on the half board, z up from the board's top, square to the plate. A tented case
stands on the desk at an angle to that frame, so a shape can also be given `on_desk`: z up from the desk.
"""
from dataclasses import dataclass
from math import cos, radians, sin

from shapely.geometry import Point, Polygon, box

XY = tuple[float, float]
XYZ = tuple[float, float, float]

THINNEST = 0.8                          # mm: no printed wall is thinner, nor what is round an insert. Shapes and checks both use it


@dataclass(frozen=True)
class Prism:
    """A flat shape, from one height to another; with `top`, it tapers to that shape, which needs as many corners."""
    shape: Polygon
    z0: float
    z1: float
    top: Polygon | None = None
    on_desk: bool = False
    floor: float | None = None          # cut off level with the desk, this far above it
    within: Polygon | None = None       # only what lies in this


@dataclass(frozen=True)
class Cylinder:
    at: XY
    radius: float
    z0: float
    z1: float


@dataclass(frozen=True)
class Tunnel:
    """A level hole with rounded corners, from one point to another; `end` is its size there, when it widens."""
    start: tuple[float, float, float]
    stop: tuple[float, float, float]
    size: XY                            # across, up
    end: XY | None = None
    corner: float = 1.0


@dataclass(frozen=True)
class Turned:
    """A flat shape turned about an axis: its x is the distance from that axis, its y the height along it, from `at`."""
    shape: Polygon
    at: XYZ = (0.0, 0.0, 0.0)
    axis: XYZ = (0.0, 0.0, 1.0)
    arc: XY = (0.0, 360.0)              # degrees, from x towards y: only this part of the turn, about an upright axis


@dataclass(frozen=True)
class Bar:
    """A flat shape drawn out along a leaning axis, between two distances from `at`. Its x is level, and its y as upright as can be."""
    shape: Polygon
    start: float
    stop: float
    at: XYZ
    axis: XYZ


Shape = Prism | Cylinder | Tunnel | Turned | Bar


@dataclass(frozen=True)
class Step:
    do: str                             # "add", "cut" or "keep": what is left is what lies in one of the shapes
    shapes: tuple[Shape, ...]


@dataclass(frozen=True)
class Tent:
    """How the half stands: turned by `degrees` about its outer edge, with the inner side up."""
    degrees: float
    edge: float                         # x of the outer edge, which stays on the desk
    under: float                        # z of that edge, in the half's frame

    def on_desk(self, x: float, y: float, z: float) -> XYZ:
        """From the half's frame to the desk's."""
        x, z, lean = x - self.edge, z - self.under, radians(self.degrees)
        return x * cos(lean) - z * sin(lean), y, x * sin(lean) + z * cos(lean)

    def floor(self, x: float, y: float) -> XY:
        """The point of the desk straight below, for the half as it lies in its frame."""
        return (x - self.edge) / cos(radians(self.degrees)), y


@dataclass(frozen=True)
class Solid:
    name: str
    steps: tuple[Step, ...]
    tent: Tent

    def add(self, *shapes: Shape) -> "Solid":
        return self._then("add", shapes)

    def cut(self, *shapes: Shape) -> "Solid":
        return self._then("cut", shapes)

    def keep(self, *shapes: Shape) -> "Solid":
        return self._then("keep", shapes)

    def _then(self, do: str, shapes: tuple[Shape, ...]) -> "Solid":
        return Solid(self.name, (*self.steps, Step(do, shapes)), self.tent) if shapes else self


def cone(at: XY, radius: float, z0: float, top: float, z1: float) -> Prism:
    """Round, from one radius to another."""
    return Prism(Point(at).buffer(radius), z0, z1, top=Point(at).buffer(top))


def rectangle(size: XY, corner: float = 0.0, at: XY = (0.0, 0.0)) -> Polygon:
    x, y = size[0] / 2 - corner, size[1] / 2 - corner
    shape = box(at[0] - x, at[1] - y, at[0] + x, at[1] + y)
    return shape.buffer(corner) if corner else shape

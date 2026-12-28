"""Solids in CadQuery: built from `core.solids`, measured, compared and written. The only place that imports it."""
from bisect import bisect_left, bisect_right
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ProcessPoolExecutor
from math import radians, sin
from multiprocessing import get_context
from pathlib import Path

import cadquery as cq
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.geometry.polygon import orient

from tuple_kb.core.solids import XY, XYZ, Bar, Cylinder, Prism, Shape, Solid, Tent, Tunnel, Turned, rectangle

Body = cq.Shape
SPOT = 0.3                              # mm2: a smaller thin spot is a corner's
MESH = (0.05, 0.2)                      # mm and radians a mesh may be off the real shape
BESIDE = 1.23e-6                        # mm: so that no cut goes quite through a corner
AT_ONCE = 4                             # processes side by side: building one part of the case takes up to 2.5 GB


def build(solid: Solid) -> cq.Shape:
    """The solid in the half's frame."""
    first, *rest = solid.steps
    if first.do != "add":
        raise ValueError(f"{solid.name} starts with '{first.do}': there is nothing to {first.do} yet")
    body, *others = (_shape(shape, solid.tent) for shape in first.shapes)
    body = body.fuse(*others) if others else body
    for step in rest:
        tools = [_shape(shape, solid.tent) for shape in step.shapes]
        if step.do == "keep":
            tools = [tools[0].fuse(*tools[1:])] if len(tools) > 1 else tools
        body = {"add": body.fuse, "cut": body.cut, "keep": body.intersect}[step.do](*tools)
    return body.clean()


def build_all(solids: Iterable[Solid]) -> list[cq.Shape]:
    """The same for several, side by side."""
    return side_by_side(build, solids)


def side_by_side(work: Callable, *each: Iterable) -> list:
    """Like `map`, in new processes: a copy of one where CAD has already run can hang."""
    with ProcessPoolExecutor(max_workers=AT_ONCE, mp_context=get_context("spawn")) as pool:
        return list(pool.map(work, *each))


def gather(solid: Solid) -> cq.Shape:
    """Like `build`, for a solid that is only compared with others: its shapes side by side, which is much quicker."""
    if len(solid.steps) > 1:
        return build(solid)
    return cq.Compound.makeCompound([_shape(shape, solid.tent) for shape in solid.steps[0].shapes])


def moved(body: cq.Shape, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> cq.Shape:
    return body.translate(cq.Vector(x, y, z))


def tipped(body: cq.Shape, at: tuple[float, float], degrees: float) -> cq.Shape:
    """Turned about a line from left to right, at y and z, with its back up."""
    return body.rotate(cq.Vector(0, *at), cq.Vector(1, *at), degrees)


def space_of(bodies: Iterable[cq.Shape], more: float) -> cq.Shape:
    """A box round all of them, and so much wider."""
    boxes = [body.BoundingBox() for body in bodies]
    low = [min(getattr(b, f"{axis}min") for b in boxes) - more for axis in "xyz"]
    size = [max(getattr(b, f"{axis}max") for b in boxes) + more - at for axis, at in zip("xyz", low, strict=True)]
    return cq.Solid.makeBox(*size, cq.Vector(*low))


def within(body: cq.Shape, room: cq.Shape) -> cq.Shape:
    return body.copy().intersect(room)


def behind(body: cq.Shape, y: float, x0: float, x1: float) -> cq.Shape:
    """What is left when all in front of `y` is cut away, and all beside x0 and x1."""
    return body.copy().intersect(cq.Workplane().box(x1 - x0, 500, 500, centered=(False, False, True)).translate((x0, y, 0)).val())


def upside_down(body: cq.Shape) -> cq.Shape:
    return body.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)


def stood(body: cq.Shape, up: XYZ) -> cq.Shape:
    """Turned so that `up` points up, and stood at height 0."""
    turned = body.moved(_leaning((0, 0, 0), up).inverse)
    return turned.translate(cq.Vector(0, 0, -turned.BoundingBox().zmin))


def mirrored(body: cq.Shape) -> cq.Shape:
    """Left and right changed over."""
    return body.mirror("YZ")


def on_desk(body: cq.Shape, tent: Tent) -> cq.Shape:
    """From the half's frame to the desk's: the outer edge at x = 0 and z = 0, the inner side up."""
    return body.translate(cq.Vector(-tent.edge, 0, -tent.under)).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -tent.degrees)


def from_desk(body: cq.Shape, tent: Tent) -> cq.Shape:
    turned = body.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), tent.degrees)
    return turned.translate(cq.Vector(tent.edge, 0, tent.under))


def overlap(a: cq.Shape, b: cq.Shape) -> float:
    """The volume they share, in mm3."""
    one, other = a.BoundingBox(), b.BoundingBox()
    if any(getattr(one, f"{x}max") < getattr(other, f"{x}min") or getattr(other, f"{x}max") < getattr(one, f"{x}min") for x in "xyz"):
        return 0.0
    return a.intersect(b).Volume()


def write(body: cq.Shape, path: Path) -> None:
    """As STEP or STL, by the file's ending."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".step":
        body.exportStep(str(path))
    else:
        body.exportStl(str(path), *MESH)


def size_of(file: Path) -> tuple[tuple[float, float], ...]:
    """Where a STEP file's part begins and ends along x, y and z."""
    around = cq.importers.importStep(str(file)).val().BoundingBox()
    return (around.xmin, around.xmax), (around.ymin, around.ymax), (around.zmin, around.zmax)


def _shape(shape: Shape, tent: Tent) -> cq.Shape:
    if isinstance(shape, Cylinder):
        return cq.Solid.makeCylinder(shape.radius, shape.z1 - shape.z0, cq.Vector(*shape.at, shape.z0))
    if isinstance(shape, Tunnel):
        return _tunnel(shape)
    if isinstance(shape, Turned):
        return _turned(shape)
    if isinstance(shape, Bar):
        return _extrude(shape.shape, shape.start, shape.stop).moved(_leaning(shape.at, shape.axis))
    body = _taper(shape) if shape.top else _extrude(shape.shape, shape.z0, shape.z1)
    if shape.within is not None:
        body = body.intersect(_extrude(shape.within, shape.z0, shape.z1))
    if shape.floor is not None:
        far = 1000.0
        level = cq.Solid.makeBox(2 * far, 2 * far, far, cq.Vector(-far, -far, shape.floor - far))
        body = body.intersect(from_desk(level, tent))
    return from_desk(body, tent) if shape.on_desk else body


def _extrude(shape: Polygon, z0: float, z1: float) -> cq.Shape:
    outer, *holes = (_wire(ring.coords, z0) for ring in (orient(shape).exterior, *orient(shape).interiors))
    return cq.Solid.extrudeLinear(outer, holes, cq.Vector(0, 0, z1 - z0))


def _taper(shape: Prism) -> cq.Shape:
    if shape.shape.interiors or shape.top.interiors:
        raise ValueError("a tapered shape has no holes: cut them out")
    low, high = (orient(ring).exterior.coords for ring in (shape.shape, shape.top))
    if len(low) != len(high):
        raise ValueError(f"a taper needs as many corners at both ends, not {len(low) - 1} and {len(high) - 1}")
    return cq.Solid.makeLoft([_wire(low, shape.z0), _wire(high, shape.z1)], True)


def _tunnel(shape: Tunnel) -> cq.Shape:
    along = cq.Vector(*shape.stop) - cq.Vector(*shape.start)
    across = along.cross(cq.Vector(0, 0, 1)).normalized()
    wires = []
    for at, size in ((shape.start, shape.size), (shape.stop, shape.end or shape.size)):
        corners = list(orient(rectangle(size, shape.corner)).exterior.coords)[:-1]
        wires.append(cq.Wire.makePolygon([cq.Vector(*at) + across * u + cq.Vector(0, 0, v) for u, v in corners], close=True))
    return cq.Solid.makeLoft(wires, True)


def _turned(shape: Turned) -> cq.Shape:
    start, stop = shape.arc
    outline = cq.Wire.makePolygon([cq.Vector(r, 0, h) for r, h in orient(shape.shape).exterior.coords[:-1]], close=True)
    body = cq.Solid.revolve(outline, [], stop - start, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
    return body.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), start).moved(_leaning(shape.at, shape.axis))


def _leaning(at: XYZ, axis: XYZ) -> cq.Location:
    """To a frame at `at` whose z is along the axis, and whose x is level."""
    return cq.Location(cq.Plane(at, (1, 0, 0) if axis[:2] == (0, 0) else (-axis[1], axis[0], 0), axis))


def _wire(coords, z: float) -> cq.Wire:
    return cq.Wire.makePolygon([cq.Vector(x, y, z) for x, y in list(coords)[:-1]], close=True)


def overhangs(body: cq.Shape, steepest: float, layer: float = 0.2) -> list[tuple[float, float, XYZ]]:
    """Faces that lean out by more than `steepest` degrees from upright, and don't lie on the bed. For each one its area, how far
    it reaches past the layer printed before it, and where that is. The body stands as it is printed."""
    bed, lean = body.BoundingBox().zmin, []
    for face in body.Faces():
        corners, triangles = face.tessellate(*MESH)
        over = [area for triangle in triangles if (area := _hangs(*(corners[i] for i in triangle), sin(radians(steepest)), bed))]
        if sum(over) > 0.01:
            middles = [(corners[a] + corners[b] + corners[c]) / 3 for a, b, c in triangles]
            lean.append((sum(over), [at.toTuple() for at in (*corners, *middles)]))
    heights = sorted({_below(at, layer) for _, points in lean for at in points})
    plastic = dict(zip(heights, _sliced(_mesh(body), heights), strict=True)) if lean else {}

    def reach(at: XYZ) -> float:
        area = plastic[_below(at, layer)]
        return float("inf") if area.is_empty else area.distance(Point(at[:2]))
    return [(area, reach(far), far) for area, points in lean for far in [max(points, key=reach)]]


def _below(at: XYZ, layer: float) -> float:
    return round(at[2] - layer, 1) - BESIDE


def thin(body: cq.Shape, wall: float, alone: float, high: float, layer: float = 0.2) -> list[tuple[float, XYZ]]:
    """Where it is thinner than `wall`, printed as it stands: how high that goes on, and where. A sloping edge is thin too, but not
    for long at the same place, so that counts from `high` on; and from `alone` on where nothing else is beside it, like a ring's rim."""
    before: list[tuple[BaseGeometry, float]] = []
    found: dict[float, tuple[float, XYZ]] = {}                  # by where each spot starts
    for z, area in _layers(body, layer):
        now = []
        for piece in _pieces(area):
            solid = piece.buffer(MESH[0] - wall / 2).buffer(wall / 2 - MESH[0] + 0.02)  # the mesh may be off on both sides
            for spot in _pieces(piece.difference(solid)):
                if spot.area < SPOT:
                    continue
                same = [(old.intersection(spot), since) for old, since in before]
                stays, start = min(((area, since) for area, since in same if area.area >= SPOT), key=lambda s: s[1],
                           default=(spot, z - layer))
                now.append((stays, start))
                if z - start > (alone if solid.is_empty else high) - layer / 2:
                    found[start] = (z - start, (spot.centroid.x, spot.centroid.y, z))
        before = now
    return list(found.values())


def in_the_air(body: cq.Shape, reach: float, layer: float = 0.2) -> list[tuple[float, XYZ]]:
    """What a layer has further than `reach` from the one below it, like the tip of something that hangs down: its area, and where."""
    out, below = [], None
    for z, area in _layers(body, layer):
        if below is not None:
            loose = (piece for piece in _pieces(area.difference(below.buffer(reach))) if piece.area >= 0.05)
            out += [(piece.area, (piece.centroid.x, piece.centroid.y, z)) for piece in loose]
        below = area
    return out


def on_the_bed(body: cq.Shape, layer: float = 0.2) -> list[tuple[float, XY]]:
    """The separate pieces of the first layer: how large each is, in mm2, and where."""
    _, first = next(_layers(body, layer))
    return [(piece.area, (piece.centroid.x, piece.centroid.y)) for piece in _pieces(first)]


def _pieces(area: BaseGeometry) -> list[BaseGeometry]:
    return [piece for piece in getattr(area, "geoms", [area]) if not piece.is_empty]


def cubes(body: cq.Shape, size: float, low: XYZ, high: XYZ) -> np.ndarray:
    """Which cubes of a grid from one corner to the other have their middle in the body."""
    x, y = (np.arange(at + size / 2, end, size) for at, end in zip(low[:2], high[:2], strict=True))
    layers = [shapely.contains_xy(area, *np.meshgrid(x, y, indexing="ij")) for _, area in _layers(body, size, low[2], high[2])]
    return np.stack(layers, axis=2)


def _layers(body: cq.Shape, layer: float, start: float | None = None, end: float | None = None) -> Iterator[tuple[float, BaseGeometry]]:
    """What a printer lays down, from the bed up, or from one height to another: the height of each layer's middle, and its area."""
    mesh = _mesh(body)
    low = min(corner[2] for corners in mesh for corner in corners) if start is None else start
    high = max(corner[2] for corners in mesh for corner in corners) if end is None else end
    middles = [low + (n + 0.5) * layer + BESIDE for n in range(int((high - low) / layer))]
    yield from zip(middles, _sliced(mesh, middles), strict=True)


def _mesh(body: cq.Shape) -> list[tuple[XYZ, ...]]:
    """Its triangles, with the corners of each from the bottom up."""
    corners, triangles = body.copy().tessellate(*MESH)          # a new mesh: one made face by face has gaps between them
    points = [(round(p.x, 5), round(p.y, 5), round(p.z, 5)) for p in corners]
    return [tuple(sorted((points[i] for i in triangle), key=lambda p: p[2])) for triangle in triangles]


def _sliced(mesh: list[tuple[XYZ, ...]], heights: list[float]) -> Iterator[BaseGeometry]:
    """The body's area at each of the heights, which are in order and never quite at a corner's."""
    cut: list[list[tuple[XY, XY]]] = [[] for _ in heights]
    for a, b, c in mesh:
        for n in range(bisect_right(heights, a[2]), bisect_left(heights, c[2])):
            z = heights[n]
            cut[n].append((_at_height(a, c, z), _at_height(a, b, z) if z < b[2] else _at_height(b, c, z)))
    for lines in cut:
        area = Polygon()
        for ring in sorted((Polygon(ring) for ring in _closed(lines)), key=lambda r: -r.area):    # one inside another is a hole in it
            area = area.symmetric_difference(ring.buffer(0))
        yield area


def _at_height(a: XYZ, b: XYZ, z: float) -> XY:
    share = (z - a[2]) / (b[2] - a[2])
    return round(a[0] + share * (b[0] - a[0]), 4), round(a[1] + share * (b[1] - a[1]), 4)


def _closed(lines: list[tuple[XY, XY]]) -> Iterator[list[XY]]:
    """The rings that lines make, end to end."""
    ends: dict[XY, list[XY]] = {}
    for a, b in lines:
        if a != b:
            ends.setdefault(a, []).append(b)
            ends.setdefault(b, []).append(a)
    while ends:
        ring = [next(iter(ends))]
        while following := ends.get(ring[-1]):
            ring.append(following.pop())
            ends[ring[-1]].remove(ring[-2])
            for at in ring[-2:]:
                if not ends[at]:
                    del ends[at]
        if ring[0] != ring[-1]:
            raise ValueError(f"the mesh has a gap at {ring[-1]}")
        if len(ring) > 3:
            yield ring


def _hangs(a: cq.Vector, b: cq.Vector, c: cq.Vector, limit: float, bed: float) -> float:
    """The triangle's area, if it leans out too far and is above the bed."""
    normal = (b - a).cross(c - a)
    steep = normal.Length > 0 and -normal.z / normal.Length > limit
    return normal.Length / 2 if steep and min(a.z, b.z, c.z) > bed + 0.05 else 0.0

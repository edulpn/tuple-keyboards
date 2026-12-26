"""Solids in CadQuery: built from `core.solids`, measured, compared and written. The only place that imports it."""
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from math import radians, sin
from multiprocessing import get_context
from pathlib import Path

import cadquery as cq
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

from tuple_kb.core.solids import Cylinder, Prism, Shape, Solid, Tent, Tunnel, rectangle

Body = cq.Shape
MESH = (0.05, 0.2)                      # mm and radians a mesh may be off the real shape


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
    """The same for several, side by side. In new processes: a copy of one where CAD has already run can hang."""
    with ProcessPoolExecutor(max_workers=4, mp_context=get_context("spawn")) as pool:
        return list(pool.map(build, solids))


def gather(solid: Solid) -> cq.Shape:
    """Like `build`, for a solid that is only compared with others: its shapes side by side, which is much quicker."""
    if len(solid.steps) > 1:
        return build(solid)
    return cq.Compound.makeCompound([_shape(shape, solid.tent) for shape in solid.steps[0].shapes])


def raised(body: cq.Shape, by: float) -> cq.Shape:
    return body.translate(cq.Vector(0, 0, by))


def upside_down(body: cq.Shape) -> cq.Shape:
    return body.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)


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


def _wire(coords, z: float) -> cq.Wire:
    return cq.Wire.makePolygon([cq.Vector(x, y, z) for x, y in list(coords)[:-1]], close=True)


def overhangs(body: cq.Shape, steepest: float) -> list[tuple[float, float, tuple[float, float, float]]]:
    """Faces that would be printed over nothing: leaning out by more than `steepest` degrees from upright, and not on the bed.
    For each one its area, its width and its middle. The body stands as it is printed."""
    bed, out = body.BoundingBox().zmin, []
    for face in body.Faces():
        corners, triangles = face.tessellate(*MESH)
        over = sum(_hangs(*(corners[i] for i in triangle), sin(radians(steepest)), bed) for triangle in triangles)
        if over > 0.01:
            out.append((over, 2 * over / sum(edge.Length() for edge in face.Edges()), face.Center().toTuple()))
    return out


def _hangs(a: cq.Vector, b: cq.Vector, c: cq.Vector, limit: float, bed: float) -> float:
    """The triangle's area, if it leans out too far and is above the bed."""
    normal = (b - a).cross(c - a)
    steep = normal.Length > 0 and -normal.z / normal.Length > limit
    return normal.Length / 2 if steep and min(a.z, b.z, c.z) > bed + 0.05 else 0.0

"""How much resistance the copper itself has, from its real shape: tracks, pads, vias and the ground pour as KiCad fills it.

Each face is a sheet of small squares, every one joined to its neighbours by the resistance of a square of copper.
"""
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from tuple_kb.core.board import FACES, Area, Board, Placed

COPPER = 1.72e-5 * 1.16                 # ohm mm, at 60 C
SHEET_OHMS = COPPER / 0.035             # a square of 1 oz copper
BARREL_OHMS = COPPER * 1.6 / (np.pi * 0.3 * 0.018)      # a 0.3 mm via, plated 18 um, through a 1.6 mm board
SOLDERED = 1e6                          # siemens: a soldered pad is at one voltage all over

Contact = tuple[Polygon, str]           # a pad's shape on the board, and the faces it is on


@dataclass(frozen=True)
class Sheet:
    """The copper of one net."""
    shapes: Mapping[str, Polygon]       # by face
    through: tuple[Point, ...]          # where the two faces are joined


def sheet(board: Board, net: str, poured: Iterable[Area] = ()) -> Sheet:
    shapes: dict[str, list[Polygon]] = {face: [] for face in FACES}
    through = [Point(via.at) for via in board.vias if via.net == net]
    for track in board.tracks:
        if track.net == net:
            shapes[track.face].append(LineString(track.points).buffer(track.width / 2))
    for via in board.vias:
        if via.net == net:
            for face in FACES:
                shapes[face].append(Point(via.at).buffer(via.size / 2))
    for part, pad, pads_net in board.pads():
        if pads_net == net:
            for face in pad.faces:
                shapes[face].append(part.move(pad.shape()))
            if pad.drill:
                through.append(Point(part.point(pad.at)))
    for area in poured:
        if area.net == net:
            for face in area.faces:
                shapes[face].append(area.shape)
    return Sheet({face: unary_union(found) for face, found in shapes.items()}, tuple(through))


def contacts(part: Placed, pad_name: str, face: str) -> list[Contact]:
    """A part's pads of one name, as the part meets them on this face. Pins that go through meet both faces."""
    return [(part.move(pad.shape()), pad.faces) for pad in part.footprint.pads if pad.name == pad_name and face in pad.faces]


def ohms(copper: Sheet, source: Sequence[Contact], loads: Sequence[Sequence[Contact]], step: float) -> np.ndarray:
    """From the source to each load, in ohm, while every load draws the same share of the current. So the voltage lost on the
    way to a load is this times the whole current."""
    x0, y0, x1, y1 = unary_union(list(copper.shapes.values())).bounds
    xs, ys = np.arange(x0 + step / 2, x1, step), np.arange(y0 + step / 2, y1, step)
    grid_x, grid_y = np.meshgrid(xs, ys)
    number, count = {}, 0
    for face in FACES:
        shapely.prepare(copper.shapes[face])
        inside = shapely.contains_xy(copper.shapes[face], grid_x, grid_y)
        number[face] = np.where(inside, np.cumsum(inside).reshape(inside.shape) - 1 + count, -1)
        count += int(inside.sum())
    joints: list[tuple[np.ndarray, np.ndarray, float]] = []
    for cells in number.values():
        for a, b in ((cells[:, :-1], cells[:, 1:]), (cells[:-1], cells[1:])):
            both = (a >= 0) & (b >= 0)
            joints.append((a[both], b[both], 1 / SHEET_OHMS))
    for point in copper.through:
        i, j = int((point.y - y0) / step), int((point.x - x0) / step)
        a, b = (number[face][i, j] for face in FACES)
        if a >= 0 and b >= 0:
            joints.append((np.array([a]), np.array([b]), 1 / BARREL_OHMS))

    ends = [source, *loads]                                     # each a node of its own, soldered to the cells of its pads
    for end, pads in enumerate(ends):
        found = []
        for shape, faces in pads:
            near = _cells(shape.bounds, x0, y0, step)           # only these can be in the pad
            inside = shapely.contains_xy(shape, grid_x[near], grid_y[near])
            found += [number[face][near][inside] for face in faces]
        cells = np.unique(np.concatenate(found))
        cells = cells[cells >= 0]
        if not len(cells):
            raise ValueError(f"contact {end} meets none of this net's copper")
        joints.append((cells, np.full(len(cells), count + end), SOLDERED))
    a, b = (np.concatenate([joint[k] for joint in joints]) for k in (0, 1))
    siemens = np.concatenate([np.full(len(joint[0]), joint[2]) for joint in joints])
    size = count + len(ends)
    used = _joined_to(count, a, b, size)
    if not used[count:].all():
        raise ValueError("the copper doesn't reach every contact")
    rows, cols = np.concatenate([a, b, a, b]), np.concatenate([b, a, a, b])
    matrix = coo_matrix((np.concatenate([-siemens, -siemens, siemens, siemens]), (rows, cols)), (size, size)).tocsr()
    keep = used.copy()
    keep[count] = False                                         # the source is at zero volts
    current = np.zeros(size)
    current[count + 1:] = 1 / len(loads)
    volts = np.zeros(size)
    volts[keep] = spsolve(matrix[keep][:, keep].tocsc(), current[keep], permc_spec="MMD_AT_PLUS_A")
    return volts[count + 1:]


def _cells(bounds: tuple[float, ...], x0: float, y0: float, step: float) -> tuple[slice, slice]:
    left, low, right, high = bounds
    return (slice(max(0, int((low - y0) / step) - 1), int((high - y0) / step) + 2),
            slice(max(0, int((left - x0) / step) - 1), int((right - x0) / step) + 2))


def _joined_to(node: int, a: np.ndarray, b: np.ndarray, size: int) -> np.ndarray:
    _, label = connected_components(coo_matrix((np.ones(len(a)), (a, b)), (size, size)), directed=False)
    return label == label[node]

"""A module's board, from the carrier its plugin brings."""
from collections.abc import Iterable

from shapely.geometry import box

from tuple_kb.build.half_board import screw_holes, screw_rooms
from tuple_kb.core import schematic
from tuple_kb.core.board import FACES, Area, Board, Placed
from tuple_kb.core.footprints import FOOTPRINTS
from tuple_kb.core.plugin import Plugin
from tuple_kb.core.resolver import Design

POUR_EDGE = 0.5                         # mm between the ground pour and the board's edge


def on_boards(designs: Iterable[Design]) -> list[Plugin]:
    """The designs' modules that have a board, each once."""
    modules = {plugin.id: plugin for design in designs for half in design.halves.values() for plugin in half.plugins if plugin.carrier}
    return list(modules.values())


def lay_out(module: Plugin) -> Board:
    carrier = module.carrier
    shape = box(*carrier.outline).buffer(-carrier.corner).buffer(carrier.corner)
    copper = [wire.copper() for wire in carrier.wires]
    return Board(module.id, shape,
                 tuple(Placed(ref, FOOTPRINTS[p.footprint], (p.x, p.y), p.turn, p.nets) for ref, p in carrier.parts.items()),
                 tracks=tuple(track for tracks, _ in copper for track in tracks), vias=tuple(via for _, vias in copper for via in vias),
                 areas=tuple(Area(schematic.GND, face, shape.buffer(-POUR_EDGE)) for face in FACES) + screw_rooms(carrier.screws),
                 holes=screw_holes(carrier.screws), texts=carrier.texts, drawings=carrier.drawings)

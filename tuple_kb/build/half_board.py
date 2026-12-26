"""The half board: every part of every build at its place, before any copper is drawn."""
from collections.abc import Iterable, Iterator
from dataclasses import replace

from shapely import affinity
from shapely.geometry import JOIN_STYLE, Point, Polygon, box
from shapely.ops import unary_union

from tuple_kb.build import art, key_copper
from tuple_kb.core import schematic
from tuple_kb.core.board import FACES, Area, Board, Hole, Placed
from tuple_kb.core.footprints import FOOTPRINTS, JUMPER
from tuple_kb.core.geometry import box_shape, key_centre, key_shape
from tuple_kb.core.resolver import Design

AROUND_KEYS = 1.0                       # mm of board past the keys' own area
CORNER = 3.0                            # mm, the radius of the outline's corners
# from a switch's centre, both between its LED and the next row
IN_A_KEY = {"key-diodes": (-4.2, key_copper.PARTS_Y), "led-capacitors": (3.6, key_copper.PARTS_Y)}
SCREW_HOLE, SCREW_ROOM = 2.2, 2.3        # mm: an M2 screw's hole, and the radius its head keeps free of copper
POUR_EDGE = 0.5                         # mm between the ground pour and the board's edge
ANTENNA_ROOM, ANTENNA_LENGTH = 3.0, 5.5


def screw_holes(screws: Iterable[tuple[float, float]]) -> tuple[Hole, ...]:
    return tuple(Hole(at, (SCREW_HOLE, SCREW_HOLE)) for at in screws)


def screw_rooms(screws: Iterable[tuple[float, float]]) -> tuple[Area, ...]:
    """Where no copper goes, on either face."""
    return tuple(Area(None, "FB", Point(at).buffer(SCREW_ROOM)) for at in screws)


def lay_out(design: Design) -> Board:
    shape = outline(design)
    pours = tuple(Area(schematic.GND, face, shape.buffer(-POUR_EDGE)) for face in FACES)
    tracks, vias = key_copper.tracks_and_vias(design)
    for wire in design.keyboard.wires:
        more = wire.copper()
        tracks, vias = (*tracks, *more[0]), (*vias, *more[1])
    board = Board(design.keyboard.id, shape, tuple(_parts(design)), tracks=tracks, vias=vias,
                  holes=(*screw_holes(design.keyboard.screws), *(bay.opening for bay in design.keyboard.bays.values() if bay.opening)),
                  areas=(*pours, Area(None, "FB", antenna(design), tracks=True),
                         *screw_rooms(design.keyboard.screws)),
                  texts=design.keyboard.texts, drawings=design.keyboard.drawings)
    return replace(board, drawings=(*board.drawings, *art.pattern(board)))


def antenna(design: Design) -> Polygon:
    """Around the nRF52840 board's antenna, at the end away from USB: no pour, so that the radio reaches out."""
    b = design.keyboard.controller
    return box(b.x0 - ANTENNA_ROOM, b.y0 - ANTENNA_ROOM, b.x1 + ANTENNA_ROOM, b.y0 + ANTENNA_LENGTH)


def outline(design: Design) -> Polygon:
    keys = [key_shape(k, design.pitch).buffer(AROUND_KEYS, join_style=JOIN_STYLE.mitre) for k in design.keyboard.keys]
    shape = unary_union([*keys, *(box_shape(b) for b in design.keyboard.outline)])
    # close the notches a corner radius can't follow, then round the corners
    shape = shape.buffer(2 * CORNER, join_style=JOIN_STYLE.mitre).buffer(-2 * CORNER, join_style=JOIN_STYLE.mitre)
    return shape.buffer(-CORNER, join_style=JOIN_STYLE.mitre).buffer(2 * CORNER).buffer(-CORNER).simplify(0.01)


def _parts(design: Design) -> Iterator[Placed]:
    keyboard = design.keyboard
    footprints = {place: FOOTPRINTS[name] for place, name in design.board.items()}
    footprints |= {schematic.jumper_place(jumper): JUMPER for jumper in schematic.JUMPERS}
    for number, index in enumerate(keyboard.led_order):
        key = keyboard.keys[index]
        for place, nets in schematic.of_key(key, number, len(keyboard.keys)).items():
            at = affinity.rotate(Point(IN_A_KEY.get(place, (0.0, 0.0))), key.rot, origin=(0, 0))
            x, y = key_centre(key, design.pitch)
            yield Placed(f"{place}-{key.row}{key.col}", footprints[place], (x + at.x, y + at.y), key.rot, nets)
    for place, nets in schematic.of_board(keyboard).items():
        if place == "controller":
            box = keyboard.controller
            yield Placed(place, footprints[place], ((box.x0 + box.x1) / 2, box.y0 + key_copper.CONTROLLER_END), 0.0, nets)
        else:
            where = keyboard.places[place]
            yield Placed(place, footprints[place], (where.x, where.y), where.turn, nets)


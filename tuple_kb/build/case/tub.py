"""The tub: floor, walls, the ledge that the plate's pads lie on, and what holds the battery and the board's inner end."""
from math import radians, tan

from shapely.geometry import Point, box

from tuple_kb.build.case import outlines as o
from tuple_kb.build.case import sizes as s
from tuple_kb.build.half_board import lay_out, outline
from tuple_kb.core import parts
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import XY, Cylinder, Prism, Solid, Step, Tunnel, cone, rectangle


def bed(design: Design) -> Prism:
    """The floor under the keys, level with the board: no wedge of air that rings, and thick enough not to drum."""
    return Prism(o.under_keys(design), -s.DEEP, -s.BOARD - s.UNDER_KEYS)


def tub(design: Design, screws: list[XY], ports: list[Tunnel]) -> Solid:
    keyboard, outer, inside = design.keyboard, o.outer(design), o.inside(design)
    seat, reach = s.SEAM - s.PAD, s.LEDGE_IN + s.FLOAT
    foot = seat - s.LEDGE - reach * tan(radians(s.SLOPE))           # where the slope under the ledge leaves the wall
    ledge, everywhere = o.inset(inside, reach), box(-o.FAR, -o.FAR, o.FAR, o.FAR)
    rebate = inside.buffer(s.LIP + s.LIP_GAP)
    shape = outline(design)
    standing = [body.buffer(s.PART_GAP + 0.5) for part in lay_out(design).parts for body in part.bodies("up")
                if not body.within(shape)]
    under = -s.BOARD - s.PAD
    board = shape.buffer(s.PART_GAP)
    cell = [rectangle((s.BATTERY[0] + 2 * w, s.BATTERY[1] + 2 * w), 1.0, keyboard.case.battery) for w in (0, s.CRADLE_WALL)]
    thread = rectangle((s.BATTERY[0] + 2 * s.CRADLE_WALL + 1, s.THREAD), at=keyboard.case.battery)
    reset = keyboard.places["reset-button"]
    feet = [Point(o.tent(design).floor(*at)) for at in keyboard.case.feet]
    rings = [at.buffer(s.FOOT + s.FOOT_RING[0]).difference(at.buffer(s.FOOT)) for at in feet]
    return (Solid("tub", (Step("add", (Prism(outer, -s.DEEP, s.SEAM),)),), o.tent(design))
            .cut(Prism(inside, seat, s.SEAM + 1), Prism(ledge, seat - s.LEDGE, seat),
                 Prism(inside, foot, seat - s.LEDGE, top=ledge), Prism(inside, -s.DEEP - 1, foot),
                 Prism(rebate, s.SEAM - s.LIP_DEEP - s.LIP_GAP, s.SEAM + 1),
                 Prism(inside.intersection(o.without_plate(design)), foot, s.SEAM + 1))
            .add(Prism(inside.buffer(s.WALL / 2), -s.DEEP, s.SEAM - s.PLATE, floor=s.FLOOR))
            .add(*(Cylinder(at, s.POST, -s.DEEP, s.SEAM) for at in screws),
                 *(Cylinder(at, s.HEAD_POST, -s.DEEP, -s.BOARD - s.MOVES) for at in screws),
                 *(Cylinder(at, s.PILLAR, -s.DEEP, under) for at in keyboard.case.pillars),
                 bed(design),
                 Cylinder((reset.x, reset.y), s.RESET_TUBE, -s.DEEP, -s.BOARD - parts.RESET_BUTTON.height - s.MOVES),
                 *(Prism(end, -s.DEEP, 0, floor=s.FLOOR + s.CRADLE) for end in cell[1].difference(cell[0]).difference(thread).geoms))
            .cut(*(Cylinder(at, s.SCREW, -s.DEEP, s.SEAM + 1) for at in screws),
                 *(Cylinder(at, s.HEAD, -s.DEEP, s.HEAD_TOP - s.HEAD + s.SCREW) for at in screws),
                 *(cone(at, s.HEAD, s.HEAD_TOP - s.HEAD + s.SCREW, s.SCREW, s.HEAD_TOP) for at in screws),
                 Prism(board, -s.BOARD - s.MOVES, s.SEAM + 1), *(Prism(room, -s.MOVES, s.SEAM + 1) for room in standing),
                 Cylinder((reset.x, reset.y), s.RESET, -s.DEEP, 0), *ports)
            .keep(Prism(everywhere, 0, 2 * s.DEEP, on_desk=True)).keep(Prism(outer, -s.DEEP, s.SEAM))
            .cut(*(Prism(ring, 0, s.FOOT_RING[1], on_desk=True) for ring in rings)))

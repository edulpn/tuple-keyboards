"""An EC11 encoder under the lid and the printed knob on its shaft, for every module that has one.

Alps' EC11E15244G1: its body is 4.5 mm high and touches the lid from below, 1 mm into it, which leaves room for the cable under its
board. Its bushing goes 7 mm further up, and its shaft 20 mm.
"""
from math import cos, pi, sin

from shapely.geometry import Point, Polygon, box

from tuple_kb.core.plugin import Print
from tuple_kb.core.solids import XY, Cylinder, Prism, Shape, Step, cone, rectangle

BODY_TOP = -1.0
BOARD = BODY_TOP - 4.5                  # the top of its board
BUSHING, SHAFT = BODY_TOP + 7.0, BODY_TOP + 20.0        # where they end
SHAFT_WIDE, FLAT = 3.0, 1.5             # radius, and from its middle to its flat side
FLAT_FROM = SHAFT - 6.0                 # the knob asks for a flat side this far down only: some shafts have a longer one

LOW, HIGH, WIDE, EDGE = 1.0, SHAFT + 1.2, 9.0, 1.0      # the knob: over the lid, its top, its radius, and the slope round its top
ROOM = 0.1                              # between shaft and bore, all round: its flat side turns it
RIBS, RIB, GRIP = 3, 0.5, 0.1           # and thin ribs along the round part of the shaft give a little and hold it: their radius, how far
                                        # they reach into the shaft. It comes off by hand
GROOVES, GROOVE, GROOVE_DEEP = 20, 1.2, 0.5             # for the fingers: how many, their radius, how deep
RIM = 3.0                               # round without grooves, at the top


def lid_cut(at: XY, inside: float) -> tuple[Shape, ...]:
    return Cylinder(at, 3.75, inside, LOW), Prism(rectangle((13.6, 13.1), at=at), inside, BODY_TOP)


def fills(at: XY) -> tuple[Shape, ...]:
    return (Prism(rectangle((13.0, 12.5), at=at), BOARD, BODY_TOP), Cylinder(at, 3.5, BODY_TOP, BUSHING),
            Cylinder(at, SHAFT_WIDE, BUSHING, FLAT_FROM), Prism(_shaft(at), FLAT_FROM, SHAFT),
            Prism(rectangle((15.0, 8.0), at=at), BOARD - 3.5, BOARD - 1.6))                 # its pins under the board


def printed(at: XY) -> Print:
    """It covers the whole shaft, so nothing has to be cut. The bore opens downwards, so it is printed on its top."""
    return Print((Step("add", seen(at)),
                  Step("cut", (Cylinder(at, 3.9, LOW - 1, BUSHING + 0.5), Cylinder(at, SHAFT_WIDE + ROOM, LOW, FLAT_FROM),
                               Prism(_shaft(at, ROOM), LOW, SHAFT + 0.2))),
                  Step("add", tuple(Cylinder(_round(at, SHAFT_WIDE - GRIP + RIB, pi / 3 + 2 * pi * i / RIBS), RIB, BUSHING + 0.5, FLAT_FROM)
                                    for i in range(RIBS)))), (0.0, 0.0, -1.0))


def seen(at: XY) -> tuple[Shape, ...]:
    out = WIDE + GROOVE - GROOVE_DEEP
    grip = Point(at).buffer(WIDE, quad_segs=32)
    for turn in (2 * pi * i / GROOVES for i in range(GROOVES)):
        grip = grip.difference(Point(_round(at, out, turn)).buffer(GROOVE))
    return Prism(grip, LOW, HIGH - RIM), Cylinder(at, WIDE, HIGH - RIM, HIGH - EDGE), cone(at, WIDE, HIGH - EDGE, WIDE - EDGE, HIGH)


def _round(at: XY, out: float, turn: float) -> XY:
    return at[0] + out * cos(turn), at[1] + out * sin(turn)


def _shaft(at: XY, room: float = 0.0) -> Polygon:
    x, y = at
    return Point(at).buffer(SHAFT_WIDE + room, quad_segs=32).intersection(box(x - 9, y - 9, x + FLAT + room, y + 9))

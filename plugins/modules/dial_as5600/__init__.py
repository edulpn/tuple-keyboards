from dataclasses import replace
from math import cos, pi, sin

from shapely.geometry import Point, Polygon, box

from tuple_kb.core import opening, parts
from tuple_kb.core.board import XY, Text, Wire
from tuple_kb.core.carrier import Carrier, OnBoard
from tuple_kb.core.firmware import Pointer, Qmk, Zmk
from tuple_kb.core.plugin import Body, Kind, Needs, Plugin, Print
from tuple_kb.core.signals import Signal as S
from tuple_kb.core.solids import Cylinder, Prism, Step, Turned, cone

TRACK = 0.25                        # mm
X = 2.9                             # mm from the bay's middle to the dial's, where the half board has its opening


def _on_board(footprint: str, x: float, y: float, nets: dict[str, str], part: parts.Part, turn: float = 0.0) -> OnBoard:
    return OnBoard(footprint, X + x, y, nets, part, turn)


def _wire(net: str, *path: str | XY) -> Wire:
    return Wire(net, TRACK, tuple(step if isinstance(step, str) else (X + step[0], step[1]) for step in path))


# Given from the dial's middle, which is the sensor's too. At 3.3 V both its supply pins get that. With DIR at ground it counts up when
# the dial goes clockwise. OUT and PGO stay open
CARRIER = Carrier(
    outline=(X - 13.2, -13.3, X + 12.4, 13.3),
    corner=5.0,
    parts={
        "sensor": _on_board("soic-8-above", 0.0, 0.0, {"1": "3V3", "2": "3V3", "4": "GND", "6": S.SDA, "7": S.SCL, "8": "GND"},
                            parts.AS5600, turn=180),
        "connector": _on_board("port-module-above", -8.9, 0.0, {"GND": "GND", "3V3": "3V3", "SDA": S.SDA, "SCL": S.SCL, "MISO": S.MISO},
                               parts.PORT_CONNECTOR, turn=-90),
        "capacitor": _on_board("0805-above", 6.9, -1.27, {"1": "GND", "2": "3V3"}, parts.LED_CAPACITOR, turn=90),
        "strap-miso": _on_board("0805-above", -3.6, 5.4, {"1": S.MISO, "2": "3V3"}, parts.STRAP),
        "pull-up-sda": _on_board("0805-above", -3.4, -4.8, {"1": S.SDA, "2": "3V3"}, parts.PULL_UP),
        "pull-up-scl": _on_board("0805-above", 1.6, -4.8, {"1": S.SCL, "2": "3V3"}, parts.PULL_UP),
    },
    wires=(
        _wire(S.SCL, "F", (-7.0, -2.25), (-4.9, -2.25), (-3.285, -0.635), (-2.475, -0.635), (0.0, -0.635), (0.0, -4.2), (0.6, -4.8)),
        _wire(S.SDA, "F", (-7.0, -2.75), (-5.95, -2.75), (-5.6, -3.1), "B", (-5.6, -0.665), (-4.3, 0.635), "F", (-2.475, 0.635)),
        _wire(S.SDA, "F", (-5.6, -3.1), (-5.6, -3.6), (-4.4, -4.8)),
        _wire(S.MISO, "F", (-7.0, 4.75), (-5.9, 4.75), (-5.25, 5.4), (-4.6, 5.4)),
        # 3.3 V round the back of the sensor to its right, and from there to the pull-ups
        _wire("3V3", "F", (-7.0, -1.25), (-5.4, -1.25), (-5.4, 3.0), (-5.0, 3.4), (4.3, 3.4), (4.6, 3.1), (4.6, -3.0), (2.8, -4.8),
              (2.6, -4.8)),
        _wire("3V3", "F", (-7.0, 1.25), (-5.4, 1.25)),
        _wire("3V3", "F", (-2.6, 5.4), (-2.6, 3.4)),
        _wire("3V3", "F", (4.6, -1.905), (2.475, -1.905)),
        _wire("3V3", "F", (2.475, -0.635), (4.6, -0.635), (6.535, -0.635), (6.9, -0.27)),
        _wire("3V3", "F", (-2.4, -4.8), (-2.4, -5.9), (-2.1, -6.2), (2.3, -6.2), (2.6, -5.9), (2.6, -4.8)),
        *(_wire("GND", "F", (-7.0, y), (-8.0, y), (-8.2, y * 0.73), "B") for y in (-0.75, 0.75)),
        _wire("GND", "F", (2.475, 1.905), (0.0, 1.905), "B"),
        _wire("GND", "F", (-2.475, -1.905), (-1.2, -1.905), "B"),
        _wire("GND", "F", (6.9, -2.27), (8.4, -2.27), "B"),
    ),
    texts=(Text("1k", (X - 3.6, 7.2), "F"), Text("4k7", (X - 3.6, -6.75), "F"), Text("4k7", (X + 1.6, -6.75), "F"),
           Text("100n", (X + 7.2, 1.6), "F")),
    screws=tuple((X + x, y) for x, y in ((-8.9, 10.65), (-8.9, -10.65), (8.8, -10.65), (8.8, 10.65))),
)

# A 608 bearing, 22 x 8 x 7 mm, goes into the lid from above and lies on a ledge under its outer ring. The dial turns on it by an axle,
# with a magnet in its lower end over the sensor. The board is as deep as the trackball's, so the cable takes the same way
AT = (X, 0.0)
BALL_RACE, TALL, BORE = 11.0, 7.0, 4.0  # the bearing: its radius, its height, the radius of its bore
LEDGE, HOLE, BOSS = 0.3, 9.5, 13.1      # how wide the ledge is, the radius of the hole under it, and what is round it
FLOOR = -TALL - (BALL_RACE - LEDGE - HOLE) - 0.5        # narrower by 45 degrees, so it prints without support, and then upright
BOARD = -19.8
SENSOR, GAP = 1.75, 1.35                # mm: the highest an SO-8 is, and from there to the magnet. The maker asks for 0.5 to 3
MAGNET = (3.0, 2.5)                     # its radius and height
AXLE_END = BOARD + SENSOR + GAP
POST, INSERT = 2.6, 1.6

# The axle's upper end is a hexagon that goes through the whole dial, flush with its top. The dial stands on a collar at its foot, which
# lies on the inner ring. The collar is so little wider that it prints without support, with the hexagon down
LOW, HIGH, WIDE, EDGE = 1.0, 9.0, 19.0, 1.0             # the dial: over the lid, its top, its radius, and the slope round its top
COLLAR, HEXAGON, ROOM = 5.55, 5.1, 0.1  # to their corners, less than the inner ring; and between the hexagon and the dial
GROOVES, GROOVE, GROOVE_DEEP = 36, 1.2, 0.5             # for the fingers: how many, their radius, how deep
DIMPLE_AT, DIMPLE, DIMPLE_ROUND = 12.0, 5.5, 9.0        # for one finger: from the middle, its radius, and the ball it is cut by


def _round(out: float, turn: float) -> XY:
    return X + out * cos(turn), out * sin(turn)


def _hexagon(radius: float) -> Polygon:
    return Polygon([_round(radius, pi / 3 * i) for i in range(6)])


def _grip() -> Polygon:
    dents = [Point(_round(WIDE + GROOVE - GROOVE_DEEP, 2 * pi * i / GROOVES)).buffer(GROOVE) for i in range(GROOVES)]
    whole = Point(AT).buffer(WIDE, quad_segs=32)
    for dent in dents:
        whole = whole.difference(dent)
    return whole


_DIAL = (Prism(_grip(), LOW, HIGH - EDGE), cone(AT, WIDE - GROOVE_DEEP, HIGH - EDGE, WIDE - GROOVE_DEEP - EDGE, HIGH))
_FINGER = Turned(Point(0, HIGH + (DIMPLE_ROUND**2 - DIMPLE**2) ** 0.5).buffer(DIMPLE_ROUND, quad_segs=32).intersection(box(0, 0, 99, 99)),
                 (X, DIMPLE_AT, 0.0))
_AXLE = (Prism(_hexagon(COLLAR), 0.0, LOW), Prism(_hexagon(HEXAGON), 0.0, HIGH), Cylinder(AT, BORE - 0.05, AXLE_END, 0.0))
BODY = Body(
    lid_add=(Cylinder(AT, BOSS, FLOOR, -1.5), *(Cylinder(at, POST, BOARD, -1.5) for at in CARRIER.screws)),
    lid_cut=(Cylinder(AT, BALL_RACE + 0.05, -TALL, 1.0), cone(AT, HOLE, FLOOR + 0.5, BALL_RACE - LEDGE, -TALL),
             Cylinder(AT, HOLE, FLOOR - 1, FLOOR + 0.5), *(Cylinder(at, INSERT, BOARD - 1, BOARD + 3.7) for at in CARRIER.screws)),
    inserts=tuple(Cylinder(at, INSERT, BOARD, BOARD + 3.0) for at in CARRIER.screws),
    board=BOARD,
    fills=(Prism(Point(AT).buffer(BALL_RACE, quad_segs=32).difference(Point(AT).buffer(BORE, quad_segs=32)), -TALL, 0.0),
           Cylinder(AT, MAGNET[0], AXLE_END, AXLE_END + MAGNET[1])),
    cable=opening.CABLE,
    prints={
        "dial": Print((Step("add", _DIAL), Step("cut", (_FINGER, Prism(_hexagon(HEXAGON + ROOM), LOW - 1, HIGH + 1)))),
                      looks_like="module"),
        "dial-axle": Print((Step("add", _AXLE), Step("cut", (Cylinder(AT, MAGNET[0] + 0.05, AXLE_END - 1, AXLE_END + MAGNET[1]),))),
                           (0.0, 0.0, -1.0), looks_like="module"),
    },
)

PLUGIN = Plugin(
    id="dial-as5600",
    kind=Kind.MODULE,
    title="Scroll dial on a ball bearing",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    needs=Needs(signals=(S.SDA, S.SCL, S.MISO), current_ma={"3V3": 7.5}, i2c=(0x36,)),
    parts=parts.FOR_A_MODULE,
    carrier=CARRIER,
    body=BODY,
    pointer=Pointer("as5600", scroll_step=128),                 # of 4096 in a turn: 32 steps
    outline=((X - WIDE, -WIDE), (X + WIDE, -WIDE), (X + WIDE, WIDE), (X - WIDE, WIDE)),
    items=(replace(parts.MODULE_CABLE, count=2),                # one is a spare: its stiff end gets creased
           parts.Item("608 ball bearing, 22 × 8 × 7 mm, as in skates"),
           parts.Item("round magnet, 6 × 2.5 mm, magnetised across (diametric), not from top to bottom"),
           parts.Item("M2 × 5 pan head screw", len(CARRIER.screws)), replace(parts.M2_INSERT, count=len(CARRIER.screws))),
)

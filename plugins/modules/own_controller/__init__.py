from dataclasses import replace

from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from tuple_kb.core import adapter, parts
from tuple_kb.core.firmware import Pointer, Qmk, Zmk
from tuple_kb.core.plugin import Body, Kind, Needs, Plugin, Print
from tuple_kb.core.schematic import RAW
from tuple_kb.core.solids import Cylinder, Prism, Step, cone, rectangle

# Waveshare's RP2040-Touch-LCD-1.28 as the example: a round touchscreen with its own RP2040. From its drawing: a disc, and a tail for its
# USB socket, here to the left. Its connector is on its back, at the right. How thick it is the drawing doesn't say, so nothing here
# depends on that: it hangs by the edge of its glass in a bezel, which has four screws from below, and there is room for 8 mm of it
DISC, LONG, TAIL, TAIL_END, TAIL_LONG = 18.75, 39.49, 26.52, 12.74, 6.89       # mm: its radius; its length; the tail's width where it
                                                                                # begins and where it ends, and how long that part is
MIDDLE = (LONG / 2 - DISC, 0.0)         # of the disc
_START = MIDDLE[0] + DISC - LONG
UNIT = unary_union([Point(MIDDLE).buffer(DISC, quad_segs=32),
                    Polygon([(_START, -TAIL_END / 2), (_START + TAIL_LONG, -TAIL / 2), (MIDDLE[0], -DISC / 2), (MIDDLE[0], DISC / 2),
                             (_START + TAIL_LONG, TAIL / 2), (_START, TAIL_END / 2)])])
SEEN = 16.8                             # radius: the picture is 32.4 mm across

PLAY = 0.3                              # mm round it
TOP, RIM, SLOPE = 4.0, 1.0, 2.0         # the bezel: over the lid, what is over the glass, and the slope round its top
BEZEL = (45.0, 42.8)
SCREWS = tuple((x, y) for x in (-19.2, 19.2) for y in (-18.1, 18.1))
LID, INSERT, HEAD_HOLE = 2.0, 1.6, 1.15
SCREW, SPARE = 4.0, 0.3                 # its length, and what one may be longer
GLUE = tuple((MIDDLE[0] + x, y) for x in (-14.3, 14.3) for y in (-14.3, 14.3))              # hot glue, from the disc's edge to the bezel
# its plug and the wires go past the edge of the disc and down
WIRES = box(DISC / 2, -9.0, LONG / 2 + 1.6, 9.0)
_INSIDE = UNIT.buffer(PLAY)
_WINDOW = unary_union([_INSIDE, WIRES, *(Point(at).buffer(2.5) for at in GLUE)])

_BEZEL = Print((
    Step("add", (Prism(rectangle(BEZEL, 3.0), 0.0, TOP - SLOPE),
                 Prism(rectangle(BEZEL, 3.0), TOP - SLOPE, TOP, top=rectangle((BEZEL[0] - 2 * SLOPE, BEZEL[1] - 2 * SLOPE), 1.0)))),
    Step("cut", (Prism(_INSIDE, -1.0, TOP - RIM), Prism(WIRES, -1.0, TOP - RIM - 1.0),
                 cone(MIDDLE, SEEN, TOP - RIM - 0.01, SEEN + RIM, TOP + 0.01),
                 *(Cylinder(at, INSERT, -1.0, TOP - 1.0) for at in SCREWS)))), (0.0, 0.0, -1.0),
               inserts=tuple(Cylinder(at, INSERT, 0.0, TOP - 1.0) for at in SCREWS), looks_like="lid")
BODY = Body(
    lid_cut=(Prism(_WINDOW, -LID - 1, 1.0), *(Cylinder(at, HEAD_HOLE, -LID - 1, 1.0) for at in SCREWS)),
    board=-5.5,
    fills=(Prism(UNIT, -1.5, TOP - RIM), *(Cylinder(at, 1.9, -LID - 1.6, -LID) for at in SCREWS),
           *(Cylinder(at, 1.0, -LID, -LID + SCREW + SPARE) for at in SCREWS)),
    prints={"bezel": _BEZEL},
    glass=(Cylinder(MIDDLE, SEEN, TOP - RIM - 0.1, TOP - RIM),),
)

PLUGIN = Plugin(
    id="own-controller",
    kind=Kind.MODULE,
    title="Module with its own controller (round touchscreen)",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    chip_keys=8,
    keymap={"base": "F13 F14 F15 F16 F17 F18 F19 F20"},
    needs=Needs(signals=adapter.SIGNALS, current_ma={"3V3": 2.5, RAW: 150.0}, i2c=(0x54,)),
    parts=parts.FOR_A_MODULE,
    carrier=adapter.CARRIER,
    body=BODY,
    pointer=Pointer("own", scroll_step=1),
    outline=((-BEZEL[0] / 2, -BEZEL[1] / 2), (BEZEL[0] / 2, -BEZEL[1] / 2), (BEZEL[0] / 2, BEZEL[1] / 2), (-BEZEL[0] / 2, BEZEL[1] / 2)),
    items=(parts.MODULE_CABLE, parts.Item("touchscreen with an RP2040 (Waveshare RP2040-Touch-LCD-1.28) and its 12-pin cable"),
           parts.Item("thin double-sided tape, 2 × 10 mm", 9), parts.Item("double-sided foam tape, 15 × 20 mm, as thick as the gap"),
           parts.Item("M2 × 4 pan head screw", len(SCREWS)), replace(parts.M2_INSERT, count=len(SCREWS))),
)

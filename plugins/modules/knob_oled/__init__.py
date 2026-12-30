from dataclasses import replace

from tuple_kb.core import knob, parts
from tuple_kb.core.board import Text, Wire
from tuple_kb.core.carrier import Carrier, OnBoard
from tuple_kb.core.firmware import BUTTON, Encoder, Qmk, Screen, Zmk
from tuple_kb.core.plugin import Body, Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S
from tuple_kb.core.solids import Cylinder, Prism, rectangle

TRACK = 0.25                        # mm
KNOB = (0.0, 7.5)                   # its shaft
SCREEN = (0.0, -14.2)               # the middle of the screen's own board, 38 x 12 mm, with its holes on the left
SEEN = (2.0, -14.2)                 # and of its glass

# The screen in front, as a knob there would hide it, and its board between ours and the lid. Four thin wires join its holes to the
# pads of the same names, as sellers have them in different orders
CARRIER = Carrier(
    outline=(-19.5, -20.5, 18.5, 16.5),
    parts={
        "encoder": OnBoard("ec11-switch", *KNOB, {"A": S.GPIO1, "B": S.GPIO2, "C": "GND", "S1": S.COL1, "S2": "BUTTON"}, parts.ENCODER),
        "screen": OnBoard("screen-wires", -8.19, -6.6, {"GND": "GND", "VCC": "3V3", "SCL": S.SCL, "SDA": S.SDA}, parts.OLED_091),
        "connector": OnBoard("port-module-below", 11.6, 0.0, {"GND": "GND", "3V3": "3V3", "GPIO1": S.GPIO1, "GPIO2": S.GPIO2,
                                                              "COL1": S.COL1, "ROW4": S.ROW4, "SCL": S.SCL, "SDA": S.SDA,
                                                              "CS": S.MODULE_CS},
                             parts.PORT_CONNECTOR, turn=90),
        "pull-up-a": OnBoard("0805-below", -11.0, 10.0, {"1": "3V3", "2": S.GPIO1}, parts.KNOB_PULL_UP),
        "pull-up-b": OnBoard("0805-below", -11.0, 5.0, {"1": "3V3", "2": S.GPIO2}, parts.KNOB_PULL_UP),
        "pull-up-scl": OnBoard("0805-below", -6.92, -10.0, {"1": "3V3", "2": S.SCL}, parts.PULL_UP, turn=90),
        "pull-up-sda": OnBoard("0805-below", -4.38, -10.0, {"1": "3V3", "2": S.SDA}, parts.PULL_UP, turn=90),
        "capacitor": OnBoard("0805-below", -10.46, -9.5, {"1": "GND", "2": "3V3"}, parts.LED_CAPACITOR),
        "strap-cs": OnBoard("0805-below", 9.4, 10.0, {"1": S.MODULE_CS, "2": "GND"}, parts.STRAP, turn=90),
        "diode": OnBoard("sod-123-below", 11.5, 11.5, {"A": "BUTTON", "K": S.ROW4}, parts.DIODE, turn=90),
    },
    wires=(
        Wire(S.GPIO1, TRACK, ("B", (9.56, 2.75), (7.85, 2.75), (7.7, 2.6), "F", (6.9, 3.4), (-4.2, 3.4), (-5.0, 4.2), (-5.0, 7.5),
                              (-7.5, 10.0))),
        Wire(S.GPIO1, TRACK, ("B", (-7.5, 10.0), (-10.0, 10.0))),
        Wire(S.GPIO2, TRACK, ("B", (9.56, 3.75), (8.65, 3.75), (8.3, 3.4), (-5.9, 3.4), (-7.5, 5.0), (-10.0, 5.0))),
        Wire(S.SCL, TRACK, ("B", (9.56, -2.25), (8.7, -2.25), (7.1, -0.65), (-6.27, -0.65), (-6.92, -1.3), (-6.92, -9.0))),
        Wire(S.SDA, TRACK, ("B", (9.56, -2.75), (8.5, -2.75), (7.05, -1.3), (-3.73, -1.3), (-4.38, -1.95), (-4.38, -9.0))),
        Wire("3V3", TRACK, ("B", (9.56, 1.25), (8.45, 1.25), (8.45, -1.25), (9.56, -1.25))),
        Wire("3V3", TRACK, ("B", (8.45, 0.0), (-12.0, 0.0), (-12.0, 10.0))),
        Wire("3V3", TRACK, ("B", (-12.0, 0.0), (-12.4, -0.4), (-12.4, -4.2), (-11.6, -5.0), (-10.0, -5.0), (-9.46, -5.54), (-9.46, -11.0),
                            (-4.38, -11.0))),                                                   # round the screw
        Wire(S.COL1, TRACK, ("B", (9.56, -4.75), (11.0, -4.75), "F", (12.0, -3.75), (12.0, 3.0), (10.0, 5.0), (7.0, 5.0))),
        Wire(S.ROW4, TRACK, ("B", (9.56, -3.25), (14.2, -3.25), (14.2, 8.0), (12.35, 9.85), (11.5, 9.85))),
        Wire(S.MODULE_CS, TRACK, ("B", (9.56, 4.25), (8.75, 4.25), (8.35, 4.65), (8.35, 7.45), (9.4, 8.5), (9.4, 9.0))),
        Wire("BUTTON", TRACK, ("F", (7.0, 10.0), (10.1, 13.1), "B", (11.5, 13.15))),
        *(Wire("GND", TRACK, ("B", (9.56, y), (10.8, y), "F")) for y in (-0.75, 0.75)),
        Wire("GND", TRACK, ("B", (-11.46, -9.5), (-12.0, -8.96), (-12.0, -6.6))),
    ),
    texts=(*(Text("220k", (-11.0, y), "B") for y in (11.9, 6.9)), Text("4k7", (-5.65, -12.9), "B"), Text("1k", (8.0, 12.4), "B"),
           Text("100n", (-11.6, -11.5), "B"),
           *(Text(name, (-8.19 + (i - 1.5) * 2.54, -4.9 - 3.4 * (i % 2)), "F") for i, name in enumerate(("GND", "VCC", "SCL", "SDA")))),
    # none may be over the half board's own connector, which is 7 mm under this board's left end
    screws=((-15.0, 13.5), (15.0, 13.5), (-9.5, -2.6), (2.0, -4.3)),
)

# The screen's board lies in a pocket that leaves 1.2 mm of lid, open over its glass
LID, OVER = 2.0, 1.2
BODY = Body(
    lid_add=tuple(Cylinder(at, 2.6, knob.BOARD, -LID + 0.5) for at in CARRIER.screws),
    lid_cut=(*knob.lid_cut(KNOB, -LID - 1),
             Prism(rectangle((39.4, 13.2), at=SCREEN), -LID - 1, -OVER),
             Prism(rectangle((27.0, 7.5), 1.0, SEEN), -LID - 1, 1.0),
             *(Cylinder(at, 1.6, knob.BOARD - 1, knob.BOARD + 3.7) for at in CARRIER.screws)),
    inserts=tuple(Cylinder(at, 1.6, knob.BOARD, knob.BOARD + 3.0) for at in CARRIER.screws),
    board=knob.BOARD,
    fills=(*knob.fills(KNOB), Prism(rectangle((38.0, 12.0), at=SCREEN), -OVER - 4.0, -OVER)),
    prints={"knob": knob.printed(KNOB)},
    seen=knob.seen(KNOB),
    glass=(Prism(rectangle((26.9, 7.4), 1.0, SEEN), -OVER, -OVER + 0.2),),
)

PLUGIN = Plugin(
    id="knob-oled",
    kind=Kind.MODULE,
    title="Rotary knob with a small screen (EC11, 0.91 inch OLED)",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    encoder=Encoder(S.GPIO1, S.GPIO2, pulses=15, detents=30),       # Alps EC11E15244G1
    screen=Screen(128, 32),
    needs=Needs(signals=(S.GPIO1, S.GPIO2, S.SDA, S.SCL, S.MODULE_CS, *BUTTON), current_ma={"3V3": 25.0}, i2c=(0x3C,)),
    parts=parts.FOR_A_MODULE,
    carrier=CARRIER,
    body=BODY,
    outline=((-19.5, -20.5), (18.5, -20.5), (18.5, 16.5), (-19.5, 16.5)),
    items=(parts.MODULE_CABLE, parts.Item("thin insulated wire, 30 mm", 4), parts.Item("double-sided foam tape, 1 mm thick, 10 × 30 mm", 2),
           parts.Item("M2 × 5 pan head screw", len(CARRIER.screws)),
           replace(parts.M2_INSERT, count=len(CARRIER.screws))),
)

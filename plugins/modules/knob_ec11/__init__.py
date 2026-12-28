from dataclasses import replace

from tuple_kb.core import parts
from tuple_kb.core.board import Text, Wire
from tuple_kb.core.carrier import Carrier, OnBoard
from tuple_kb.core.firmware import Encoder, ModuleKey, Qmk, Zmk
from tuple_kb.core.plugin import Body, Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S
from tuple_kb.core.solids import Cylinder, Prism, cone, rectangle

TRACK = 0.25                        # mm
SIZE = 25.0                         # mm: the knob with room for fingers around it

# The knob's shaft is in the middle. The bushing on Alps' encoder has no thread for a nut, so four screws hold the board to the
# cover plate. The cable leaves to the right. The push button is a key of the matrix: from COL1 through its diode to ROW4
CARRIER = Carrier(
    outline=(-14.8, -13.5, 17.5, 13.5),
    parts={
        "encoder": OnBoard("ec11-switch", 0.0, 0.0,
                           {"A": S.GPIO1, "B": S.GPIO2, "C": "GND", "S1": S.COL1, "S2": "BUTTON"}, parts.ENCODER),
        "connector": OnBoard("port-module-below", 11.6, 0.0, {"GND": "GND", "3V3": "3V3", "GPIO1": S.GPIO1, "GPIO2": S.GPIO2,
                                                              "COL1": S.COL1, "ROW4": S.ROW4}, parts.PORT_CONNECTOR, turn=90),
        "pull-up-a": OnBoard("0805-below", -11.0, 2.5, {"1": "3V3", "2": S.GPIO1}, parts.KNOB_PULL_UP),
        "pull-up-b": OnBoard("0805-below", -11.0, -2.5, {"1": "3V3", "2": S.GPIO2}, parts.KNOB_PULL_UP),
        "diode": OnBoard("sod-123-below", 3.2, 8.2, {"A": "BUTTON", "K": S.ROW4}, parts.DIODE),
    },
    wires=(
        Wire(S.GPIO1, TRACK, ("B", (9.56, 2.75), (8.735, 2.75), (7.485, 4.0), (3.6, 4.0), (1.1, 1.5), (-6.5, 1.5), (-7.5, 2.5))),
        Wire(S.GPIO2, TRACK, ("B", (9.56, 3.75), (8.6, 3.75), (7.7, 4.65), (3.4, 4.65), "F", (-3.75, -2.5), (-7.5, -2.5))),
        Wire(S.COL1, TRACK, ("B", (9.56, -4.75), (8.3, -4.75), (7.0, -3.45), (7.0, -2.5))),
        Wire("BUTTON", TRACK, ("F", (7.0, 2.5), (7.0, 7.5), (6.3, 8.2), "B", (4.85, 8.2))),
        Wire(S.ROW4, TRACK, ("B", (1.55, 8.2), (1.55, 9.6), "F", (7.2, 9.6), (8.35, 8.45), (8.35, -3.25), "B", (9.56, -3.25))),
        Wire("GND", TRACK, ("F", (-7.5, 0.0), (-9.6, 0.0), "B")),
        Wire(S.GPIO1, TRACK, ("B", (-7.5, 2.5), (-10.0, 2.5))),
        Wire(S.GPIO2, TRACK, ("B", (-7.5, -2.5), (-10.0, -2.5))),
        Wire("3V3", TRACK, ("B", (9.56, -1.25), (8.6, -1.25), (7.95, -0.6), (-5.0, -0.6), (-5.4, -1.0), (-5.4, -4.2), (-6.0, -4.8),
                            (-10.5, -4.8), (-12.0, -3.3), (-12.0, 2.5))),
        Wire("3V3", TRACK, ("B", (9.56, 1.25), (8.6, 1.25), (7.95, 0.6), (7.95, -0.6))),
        *(Wire("GND", TRACK, ("B", (9.56, y), (10.8, y), "F")) for y in (-0.75, 0.75)),
    ),
    texts=tuple(Text("220k", (-11.0, y), "B") for y in (4.4, -4.4)),
    screws=((-12.0, -10.7), (-12.0, 10.7), (14.0, -10.7), (14.0, 10.7)),
)

# Alps' EC11E: its body is 4.5 mm high and touches the lid from below, its bushing goes 7 mm further up through it
# the encoder's body goes 1 mm into the lid, which leaves room for the cable below its board
BODY_HIGH, BODY_TOP, LID = 4.5, -1.0, 2.0
BOARD = BODY_TOP - BODY_HIGH
BODY = Body(
    lid_add=tuple(Cylinder(at, 2.6, BOARD, -LID + 0.5) for at in CARRIER.screws),
    lid_cut=(Cylinder((0.0, 0.0), 3.75, -LID - 1, 1.0), Prism(rectangle((13.6, 13.1)), -LID - 1, BODY_TOP),
             *(Cylinder(at, 1.6, BOARD - 1, BOARD + 3.7) for at in CARRIER.screws)),
    inserts=tuple(Cylinder(at, 1.6, BOARD, BOARD + 3.0) for at in CARRIER.screws),
    board=BOARD,
    fills=(Prism(rectangle((13.0, 12.5)), BOARD, BODY_TOP), Cylinder((0.0, 0.0), 3.5, BODY_TOP, BODY_TOP + 7.0),
           Cylinder((0.0, 0.0), 3.0, BODY_TOP + 7.0, BOARD + 24.5),
           Prism(rectangle((15.0, 8.0)), BOARD - 3.5, BOARD - 1.6)),      # its pins under the board
    seen=(Cylinder((0.0, 0.0), 9.0, 1.0, 14.0), cone((0.0, 0.0), 9.0, 14.0, 8.0, 15.0)),
)

PLUGIN = Plugin(
    id="knob-ec11",
    kind=Kind.MODULE,
    title="rotary knob with a push button (EC11)",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    keys=(ModuleKey(S.ROW4, S.COL1, knob=True),),
    encoder=Encoder(S.GPIO1, S.GPIO2, pulses=15, detents=30),       # Alps EC11E15244G1
    needs=Needs(signals=(S.GPIO1, S.GPIO2), current_ma={"3V3": 0.1}),       # A and B, held high by the module's own pull-ups
    parts=parts.FOR_A_MODULE,
    carrier=CARRIER,
    body=BODY,
    outline=((-SIZE / 2, -SIZE / 2), (SIZE / 2, -SIZE / 2), (SIZE / 2, SIZE / 2), (-SIZE / 2, SIZE / 2)),
    items=(parts.MODULE_CABLE, parts.Item("knob for a 6 mm shaft, 18 mm wide at most"),
           parts.Item("M2 × 5 pan head screw", len(CARRIER.screws)),
           replace(parts.M2_INSERT, count=len(CARRIER.screws))),
)

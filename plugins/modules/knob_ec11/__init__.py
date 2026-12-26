from dataclasses import replace

from tuple_kb.core import parts, vik
from tuple_kb.core.board import Text, Wire
from tuple_kb.core.carrier import Carrier, OnBoard
from tuple_kb.core.firmware import Encoder, Qmk, Zmk
from tuple_kb.core.plugin import Body, Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S
from tuple_kb.core.solids import Cylinder, Prism, cone, rectangle

TRACK = 0.25                        # mm
SIZE = 25.0                         # mm: the knob with room for fingers around it

# The knob's shaft is in the middle. The bushing on Alps' encoder has no thread for a nut, so four screws hold the board to the
# cover plate. The cable leaves to the right, and the push button's two wires to the half board go in at the front
CARRIER = Carrier(
    outline=(-14.8, -10.8, 17.5, 10.8),
    parts={
        "encoder": OnBoard("ec11-switch", 0.0, 0.0,
                           {"A": S.GPIO1, "B": S.GPIO2, "C": "GND", "S1": "BUTTON-1", "S2": "BUTTON-2"}, parts.ENCODER),
        "connector": OnBoard("vik-module-below", 12.5, 0.0, {"GND": "GND", "GPIO1": S.GPIO1, "GPIO2": S.GPIO2},
                             parts.VIK_CONNECTOR, turn=90),
        "button": OnBoard("header-2", -6.2, -8.7, {"1": "BUTTON-2", "2": "BUTTON-1"}, parts.BUTTON_HEADER),
    },
    wires=(
        Wire(S.GPIO1, TRACK, ("F", (-7.5, 2.5), (-5.25, 0.25), (8.9, 0.25), "B", (10.46, 0.25))),
        Wire(S.GPIO2, TRACK, ("B", (-7.5, -2.5), (-4.1, 0.9), (8.4, 0.9), (8.75, 1.25), (10.46, 1.25))),
        Wire("GND", TRACK, ("F", (-7.5, 0.0), (-5.0, -2.5), "B")),
        Wire("GND", TRACK, ("B", (10.46, -2.25), (8.9, -2.25), "F")),
        Wire("BUTTON-1", TRACK, ("F", (7.0, -2.5), (7.0, -7.0), (5.3, -8.7), (-4.93, -8.7))),
        Wire("BUTTON-2", TRACK, ("F", (7.0, 2.5), (7.0, 6.3), (5.5, 7.8), (-7.8, 7.8), (-9.2, 6.4), (-9.2, -6.97), (-7.47, -8.7))),
    ),
    texts=(Text("BUTTON", (-0.6, -8.7), "F"), Text("BUTTON", (-0.6, -8.7), "B")),
    drawings=(vik.logo((6.4, 7.4), "B", 1.1),),
    screws=((-12.0, -8.0), (-12.0, 8.0), (14.0, -8.0), (14.0, 8.0)),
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
    encoder=Encoder(S.GPIO1, S.GPIO2, pulses=15, detents=30),       # Alps EC11E15244G1
    needs=Needs(signals=(S.GPIO1, S.GPIO2), button=True),        # A and B, held high by the controller's own pull-ups
    parts={"module-connector": parts.VIK_CONNECTOR, "module-button": parts.BUTTON_HEADER,
           "button-diode": parts.DIODE},
    carrier=CARRIER,
    body=BODY,
    outline=((-SIZE / 2, -SIZE / 2), (SIZE / 2, -SIZE / 2), (SIZE / 2, SIZE / 2), (-SIZE / 2, SIZE / 2)),
    items=(parts.MODULE_CABLE, parts.Item("thin stranded wire for the push button, 80 mm", 2),
           parts.Item("knob for a 6 mm shaft, 18 mm wide at most"),
           parts.Item("M2 × 5 pan head screw", len(CARRIER.screws)),
           replace(parts.M2_INSERT, count=len(CARRIER.screws))),
)

from tuple_kb.core import parts
from tuple_kb.core.board import Text, Wire
from tuple_kb.core.carrier import Carrier, OnBoard
from tuple_kb.core.plugin import Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S

TRACK = 0.25                        # mm
SIZE = 25.0                         # mm: the knob with room for fingers around it

# The knob's shaft is in the middle. The bushing on Alps' encoder has no thread for a nut, so four screws hold the board to the
# cover plate. The cable leaves to the right, and the push button's two wires to the half board go in at the front
CARRIER = Carrier(
    outline=(-14.8, -10.8, 17.5, 10.8),
    parts={
        "encoder": OnBoard("ec11-switch", 0.0, 0.0, {"A": S.GPIO1, "B": S.GPIO2, "C": "GND", "S1": "BUTTON-1", "S2": "BUTTON-2"}),
        "connector": OnBoard("vik-module-below", 12.5, 0.0, {"GND": "GND", "GPIO1": S.GPIO1, "GPIO2": S.GPIO2}, turn=90),
        "button": OnBoard("header-2", -6.2, -8.7, {"1": "BUTTON-2", "2": "BUTTON-1"}),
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
    screws=((-12.0, -8.0), (-12.0, 8.0), (14.0, -8.0), (14.0, 8.0)),
)

PLUGIN = Plugin(
    id="knob-ec11",
    kind=Kind.MODULE,
    title="rotary knob with a push button (EC11)",
    firmware=frozenset({"qmk", "zmk"}),
    needs=Needs(signals=(S.GPIO1, S.GPIO2), button=True),        # A and B, held high by the controller's own pull-ups
    parts={"module-connector": parts.VIK_CONNECTOR, "module-button": parts.BUTTON_HEADER,
           "button-diode": parts.DIODE},
    carrier=CARRIER,
    outline=((-SIZE / 2, -SIZE / 2), (SIZE / 2, -SIZE / 2), (SIZE / 2, SIZE / 2), (-SIZE / 2, SIZE / 2)),
)

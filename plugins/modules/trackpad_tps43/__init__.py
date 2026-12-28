from tuple_kb.core import parts
from tuple_kb.core.board import Text, Wire
from tuple_kb.core.carrier import Carrier, OnBoard
from tuple_kb.core.firmware import Pointer, Qmk, Zmk
from tuple_kb.core.plugin import Body, Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S
from tuple_kb.core.solids import Prism, rectangle

TRACK = 0.25                        # mm
W, H = 43.5, 40.5                   # mm, Azoteq's TPS43 at its largest: 43.30 x 40.30, +/- 0.2

# An adapter under the trackpad, which is stuck to the lid. The notch is at the back, before the module is turned for the rhs. Six
# bent wires join it to the trackpad's labelled pads, so its small cable connector stays unused. RDY is GPIO 1 and RST is GPIO 2. On
# older trackpads SDA and RST have each other's place, so every hole has its name
CARRIER = Carrier(
    outline=(2.0, -17.2, 21.2, 9.0),
    parts={
        "trackpad": OnBoard("tps43-pads", 11.7, -14.4, {"RDY": S.GPIO1, "RST": S.GPIO2, "GND": "GND", "3V3": "3V3",
                                                         "SCL": S.SCL, "SDA": S.SDA}, parts.TPS43),
        "connector": OnBoard("port-module-below", 8.7, 0.0, {"GND": "GND", "3V3": "3V3", "SDA": S.SDA, "SCL": S.SCL,
                                                              "GPIO1": S.GPIO1, "GPIO2": S.GPIO2}, parts.PORT_CONNECTOR, turn=90),
        "pull-up-scl": OnBoard("0805-below", 14.7, -10.1, {"1": S.SCL, "2": "3V3"}, parts.PULL_UP, turn=90),
        "pull-up-sda": OnBoard("0805-below", 16.7, -10.1, {"1": S.SDA, "2": "3V3"}, parts.PULL_UP, turn=90),
        "capacitor": OnBoard("0805-below", 12.5, -10.1, {"1": "GND", "2": "3V3"}, parts.LED_CAPACITOR, turn=90),
    },
    wires=(
        Wire(S.GPIO1, TRACK, ("B", (6.66, 2.75), (5.0, 2.75), (3.7, 1.45), (3.7, -11.4), (6.7, -14.4))),
        Wire(S.GPIO2, TRACK, ("B", (6.66, 3.75), (5.2, 3.75), "F", (4.7, 3.25), (4.7, -10.4), (8.7, -14.4))),
        Wire(S.SCL, TRACK, ("B", (6.66, -2.25), (4.7, -2.25), (4.7, -8.9), (8.7, -12.9), (14.7, -12.9), (14.7, -14.4))),
        Wire(S.SCL, TRACK, ("B", (14.7, -11.1), (14.7, -12.9))),
        Wire(S.SDA, TRACK, ("B", (6.66, -2.75), (5.55, -2.75), (5.4, -2.9), "F", (8.4, -2.9), (16.7, -11.2), (16.7, -14.4))),
        Wire(S.SDA, TRACK, ("B", (16.7, -11.1), (16.7, -14.4))),
        Wire("3V3", TRACK, ("B", (6.66, 1.25), (7.9, 1.25), (7.9, -9.6), "F", (12.7, -14.4))),
        Wire("3V3", TRACK, ("B", (6.66, -1.25), (7.9, -1.25))),
        Wire("3V3", TRACK, ("B", (7.9, -9.1), (16.7, -9.1))),
        *(Wire("GND", TRACK, ("B", (6.66, y), (5.55, y), "F")) for y in (-0.75, 0.75)),
        Wire("GND", TRACK, ("B", (12.5, -11.1), (10.9, -11.1), "F")),
    ),
    texts=(*(Text(name, (6.7 + 2 * i, -16.0 if i % 2 else -12.9), face)
             for i, name in enumerate(("RDY", "RST", "GND", "3V3", "SCL", "SDA")) for face in "FB"),
           Text("4k7", (16.7, -7.7), "B"), Text("100n", (13.0, -7.7), "B")),
)

# The trackpad is stuck into a pocket that leaves 1 mm of lid over it, and the adapter hangs 1 mm under its highest part
OVERLAY, THICK = 1.0, 2.03 * 1.1
BODY = Body(
    # and a groove on top shows where it is, inside the pocket's edge, where the trackpad backs the thin lid
    lid_cut=(Prism(rectangle((W + 0.4, H + 0.4), 0.5), -5.0, -OVERLAY),
             Prism(rectangle((W - 2.0, H - 2.0), 3.0).difference(rectangle((W - 3.6, H - 3.6), 2.2)), -0.3, 1.0)),
    board=-OVERLAY - THICK - 1.0,
    fills=(Prism(rectangle((W, H)), -OVERLAY - THICK, -OVERLAY),),
)

PLUGIN = Plugin(
    id="trackpad-tps43",
    kind=Kind.MODULE,
    title="Azoteq TPS43 trackpad",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    pointer=Pointer("iqs5xx", scroll_step=90, slow_layers=("system", "aim"), taps=True),               # with two fingers, one step in 2 mm
    needs=Needs(signals=(S.SDA, S.SCL, S.GPIO1, S.GPIO2), current_ma={"3V3": 5.0}, i2c=(0x74,)),
    parts=parts.FOR_A_MODULE,
    carrier=CARRIER,
    body=BODY,
    outline=((-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)),
    items=(parts.MODULE_CABLE, parts.Item("stiff bare wire, 0.5 to 0.8 mm thick, 15 mm", 6)),
)

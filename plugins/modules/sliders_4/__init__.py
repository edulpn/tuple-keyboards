from dataclasses import replace

from tuple_kb.core import parts
from tuple_kb.core.board import Text, Wire
from tuple_kb.core.carrier import Carrier, OnBoard
from tuple_kb.core.firmware import Qmk, Zmk
from tuple_kb.core.plugin import Body, Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S
from tuple_kb.core.solids import Cylinder, Prism, rectangle

FINE, TRACK, WIDE = 0.2, 0.25, 0.5  # mm. The first one to the ADC, whose contacts are 0.5 mm apart
PITCH = 10.6                        # their bodies are 9 mm wide
PLACES = tuple((i - 1.5) * PITCH for i in range(4))
SCREWS = tuple((x, y) for y in (-18.6, 18.6) for x in (-PITCH, PITCH))
END, RAIL = 14.25, 12.5             # y of their contacts, and of the 3V3 that runs along the far ones
W, H = 43.6, 42.4

# The sliders on top, everything else under them between their legs. Each is a divider from ground, at the near end, to 3V3
CARRIER = Carrier(
    outline=(-W / 2, -H / 2, W / 2, H / 2),
    parts={
        **{f"slider-{i + 1}": OnBoard("pta1543", x, 0.0, {"1": "GND", "2": f"AIN{i}", "3": "3V3", "TAB": "GND"}, parts.SLIDER, turn=90)
           for i, x in enumerate(PLACES)},
        "connector": OnBoard("port-module-below", 5.25, 0.0, {"GND": "GND", "3V3": "3V3", "SDA": S.SDA, "SCL": S.SCL, "MISO": S.MISO},
                             parts.PORT_CONNECTOR, turn=90),
        "adc": OnBoard("msop-10-below", -9.0, 0.0, {"1": "GND", "3": "GND", "4": "AIN0", "5": "AIN1", "6": "AIN2", "7": "AIN3", "8": "3V3",
                                                    "9": S.SDA, "10": S.SCL}, parts.ADS1115),
        "capacitor": OnBoard("0805-below", -9.0, -3.2, {"1": "3V3", "2": "GND"}, parts.LED_CAPACITOR),
        "strap-miso": OnBoard("0805-below", -3.0, 6.0, {"1": "3V3", "2": S.MISO}, parts.STRAP),
        "pull-up-sda": OnBoard("0805-below", -7.0, 5.4, {"1": S.SDA, "2": "3V3"}, parts.PULL_UP, turn=90),
        "pull-up-scl": OnBoard("0805-below", -3.4, -4.7, {"1": "3V3", "2": S.SCL}, parts.PULL_UP, turn=90),
    },
    wires=(
        Wire("AIN0", FINE, ("B", (-6.9, -0.5), (-5.0, -0.5), "F", (-13.35, -0.5), (-14.15, -1.3), (-14.15, -END))),
        Wire("AIN1", FINE, ("B", (-6.9, -1.0), (-5.6, -1.0), (-5.6, -12.2), (-3.55, -END))),
        Wire("AIN2", FINE, ("B", (-11.1, -1.0), (-11.1, -6.9), "F", (3.6, -6.9), (7.05, -10.35), (7.05, -END))),
        Wire("AIN3", FINE, ("B", (-11.1, -0.5), (-12.4, -0.5), (-12.4, -6.1), "F", (13.2, -6.1), (17.65, -10.55), (17.65, -END))),
        Wire(S.SCL, FINE, ("B", (-11.1, 1.0), (-11.1, 1.9), (-10.4, 2.6), (-3.1, 2.6), (-2.4, 1.9), (-2.4, -2.25), (3.21, -2.25))),
        Wire(S.SCL, TRACK, ("B", (-2.4, -2.25), (-2.4, -2.7), (-3.4, -3.7))),
        Wire(S.SDA, FINE, ("B", (-11.1, 0.5), (-12.2, 0.5), (-12.2, 2.6), (-11.4, 3.4), (-2.3, 3.4), (-1.5, 2.6), "F", (-1.5, -3.3), "B",
                           (-0.95, -2.75), (3.21, -2.75))),
        Wire(S.SDA, TRACK, ("B", (-7.0, 4.4), (-7.0, 3.4))),
        Wire(S.MISO, TRACK, ("B", (3.21, 4.75), (-0.75, 4.75), (-2.0, 6.0))),
        *(Wire("GND", TRACK, ("B", (3.21, s * 0.75), (2.0, s * 0.75), (1.65, s * 1.1), "F")) for s in (-1, 1)),
        Wire("GND", FINE, ("B", (-6.9, 0.0), (-5.7, 0.0), (-5.4, 0.3), (-5.4, 0.7), "F")),
        Wire("GND", FINE, ("B", (-6.9, 1.0), (-5.7, 1.0), (-5.4, 0.7))),
        Wire("GND", TRACK, ("B", (-8.0, -3.2), (-6.7, -3.2), "F")),
        Wire("3V3", FINE, ("B", (-11.1, 0.0), (-9.0, 0.0), (-9.0, -1.9), (-10.0, -2.9), (-10.0, -3.2))),
        Wire("3V3", TRACK, ("B", (3.21, 1.25), (5.45, 1.25), (5.45, -1.25), (3.21, -1.25))),
        Wire("3V3", TRACK, ("B", (5.45, -1.25), (5.45, -4.8), (4.5, -5.75), (-3.4, -5.75))),
        Wire("3V3", TRACK, ("B", (4.45, 1.25), (4.45, 10.0), (3.55, 10.9), (3.55, RAIL))),
        Wire("3V3", WIDE, ("B", (PLACES[0] - 1.75, RAIL), (PLACES[3] - 1.75, RAIL))),
        *(Wire("3V3", WIDE, ("B", (x - 1.75, RAIL), (x - 1.75, END))) for x in PLACES),
        Wire("3V3", TRACK, ("B", (-4.0, 6.0), (-4.0, RAIL))),
        Wire("3V3", TRACK, ("B", (-7.0, 6.4), (-7.0, RAIL))),
        Wire("3V3", FINE, ("B", (-11.1, 0.0), (-12.4, 0.0), (-13.0, 0.6), (-13.0, 2.2), (-14.5, 3.7), (-14.5, RAIL))),
    ),
    texts=(Text("100n", (-9.0, -4.95), "B"), Text("1k", (-3.0, 7.7), "B"), Text("4k7", (-9.4, 5.4), "B"), Text("4k7", (-3.4, -7.4), "B")),
    screws=SCREWS,
)

# They are too tall to go under the lid, so their bodies stand in windows and end 1 mm above its top. Between them it is a rib
LID, TALL, BOARD = 2.0, 6.5, -5.5
SHOWN = tuple(zip(PLACES, (-4.0, 3.0, 6.0, -1.0), strict=True))         # the levers in the pictures
BODY = Body(
    lid_add=tuple(Cylinder(at, 2.4, BOARD, -LID + 0.5) for at in SCREWS),
    lid_cut=(*(Prism(rectangle((9.4, 30.4), at=(x, 0.0)), -LID - 1, 1.0) for x in PLACES),
             *(Cylinder(at, 1.6, BOARD - 1, BOARD + 3.7) for at in SCREWS)),
    inserts=tuple(Cylinder(at, 1.6, BOARD, BOARD + 3.0) for at in SCREWS),
    board=BOARD,
    fills=tuple(Prism(rectangle((9.0, 30.0), at=(x, 0.0)), BOARD, BOARD + TALL) for x in PLACES),
    # the usual knob for a lever of 4 mm
    seen=tuple(Prism(rectangle((7.0, 11.0), 0.5, at), 4.0, 12.0, top=rectangle((7.0, 7.0), 0.5, at)) for at in SHOWN),
    metal=(*(Prism(rectangle((9.0, 30.0), at=(x, 0.0)).difference(rectangle((1.6, 19.0), at=(x, 0.0))), 0.0, BOARD + TALL) for x in PLACES),
           *(Prism(rectangle((4.0, 1.2), at=at), BOARD + TALL, 4.0) for at in SHOWN)),
)

PLUGIN = Plugin(
    id="sliders-4",
    kind=Kind.MODULE,
    title="Four sliders (Bourns PTA1543)",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    sliders=len(PLACES),
    needs=Needs(signals=(S.SDA, S.SCL, S.MISO), current_ma={"3V3": 1.6}, i2c=(0x48,)),
    parts=parts.FOR_A_MODULE,
    carrier=CARRIER,
    body=BODY,
    outline=((-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)),
    items=(parts.MODULE_CABLE, parts.Item("M2 × 5 pan head screw", len(SCREWS)), replace(parts.M2_INSERT, count=len(SCREWS)),
           parts.Item("slider knob for a 4 mm wide lever", len(PLACES))),
)

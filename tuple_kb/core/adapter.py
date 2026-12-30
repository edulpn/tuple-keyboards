"""The small board for whatever is joined by wires and speaks I2C: a bare screen, or a module with a controller of its own.

It turns the port's cable into six holes with names, has I2C's pull-ups and the resistor that makes the firmware ask by address. It hangs
under what it is for, and takes little of the bay, so that a module of one's own needs no board of its own.
"""
from tuple_kb.core import parts
from tuple_kb.core.board import Text, Wire
from tuple_kb.core.carrier import Carrier, OnBoard
from tuple_kb.core.schematic import RAW
from tuple_kb.core.signals import Signal as S

TRACK, WIDE = 0.25, 0.5             # mm
# RAW, up to 5 V, has only ground beside it, so that no drop of solder brings it to a pin that takes 3.3 V
HOLES = {"RAW": RAW, "GND": "GND", "INT": S.GPIO1, "3V3": "3V3", "SCL": S.SCL, "SDA": S.SDA}
AT = {name: 5.35 + 2.54 * i for i, name in enumerate(HOLES)}
HOLES_Y = 14.4

SIGNALS = (S.SDA, S.SCL, S.GPIO1, S.MISO)               # that it takes from the port, besides 3V3 and RAW
CARRIER = Carrier(
    outline=(2.0, -9.2, 21.2, 17.2),
    parts={
        "wires": OnBoard("adapter-wires", sum(AT.values()) / len(AT), HOLES_Y, HOLES, parts.WIRES),
        "connector": OnBoard("port-module-below", 8.7, 0.0, {"GND": "GND", "3V3": "3V3", "SDA": S.SDA, "SCL": S.SCL, "GPIO1": S.GPIO1,
                                                              "RAW": RAW, "MISO": S.MISO}, parts.PORT_CONNECTOR, turn=90),
        "strap-miso": OnBoard("0805-below", 7.9, 10.1, {"1": "3V3", "2": S.MISO}, parts.STRAP, turn=90),
        "capacitor": OnBoard("0805-below", 10.43, 10.1, {"1": "3V3", "2": "GND"}, parts.LED_CAPACITOR, turn=90),
        "pull-up-scl": OnBoard("0805-below", 15.51, 10.1, {"1": "3V3", "2": S.SCL}, parts.PULL_UP, turn=90),
        "pull-up-sda": OnBoard("0805-below", 18.05, 10.1, {"1": "3V3", "2": S.SDA}, parts.PULL_UP, turn=90),
    },
    wires=(
        Wire(S.GPIO1, TRACK, ("B", (6.66, 2.75), (4.7, 2.75), (3.4, 4.05), (3.4, 15.4), (4.3, 16.3), (8.53, 16.3), (10.43, 14.4))),
        Wire(S.MISO, TRACK, ("B", (6.66, 4.75), (5.9, 4.75), (5.2, 5.45), (5.2, 10.4), (5.9, 11.1), (7.9, 11.1))),
        *(Wire(RAW, TRACK, ("B", (6.66, y), (5.0, y), (4.7, 0.0))) for y in (-0.25, 0.25)),
        Wire(RAW, WIDE, ("B", (4.7, 0.0), "F", (4.7, 13.75), (5.35, 14.4))),
        *(Wire("GND", TRACK, ("B", (6.66, s * 0.75), (5.9, s * 0.75), (5.5, s * 1.15), "F")) for s in (-1, 1)),
        Wire("GND", TRACK, ("B", (10.43, 11.1), (10.43, 11.86), (7.89, 14.4))),
        Wire("3V3", TRACK, ("B", (6.66, -1.25), (7.9, -1.25), (7.9, 1.25), (6.66, 1.25))),
        Wire("3V3", TRACK, ("B", (7.9, 1.25), (7.9, 9.1))),
        Wire("3V3", WIDE, ("B", (7.9, 9.1), (18.05, 9.1))),
        Wire("3V3", WIDE, ("B", (12.5, 9.1), (12.5, 13.93), (12.97, 14.4))),
        Wire(S.SCL, TRACK, ("B", (6.66, -2.25), (13.6, -2.25), (14.2, -1.65), (14.2, 5.4), "F", (14.2, 13.09), (15.51, 14.4))),
        Wire(S.SCL, TRACK, ("B", (15.51, 11.1), (15.51, 14.4))),
        Wire(S.SDA, TRACK, ("B", (6.66, -2.75), (15.5, -2.75), (16.4, -1.85), (16.4, 5.4), "F", (16.4, 12.75), (18.05, 14.4))),
        Wire(S.SDA, TRACK, ("B", (18.05, 11.1), (18.05, 14.4))),
    ),
    texts=(*(Text(name, (x, 12.6 if i % 2 else 16.2), face) for i, (name, x) in enumerate(AT.items()) for face in "FB"),
           Text("1k", (6.0, 9.6), "B"), Text("100n", (12.7, 7.8), "B"), Text("4k7", (17.2, 7.6), "B")),
)

from dataclasses import replace

from tuple_kb.core import opening, parts
from tuple_kb.core.board import Text, Wire
from tuple_kb.core.carrier import Carrier, OnBoard
from tuple_kb.core.firmware import Contact, Qmk, Zmk
from tuple_kb.core.plugin import Body, Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S
from tuple_kb.core.solids import Cylinder, Prism, cone, rectangle

TRACK, SUPPLY = 0.25, 0.4           # mm
LEFT, RIGHT, BACK, FRONT = 1.4, 11.2, 6.65, -6.65       # their bodies are 8 mm wide and 13 mm long, their nuts 9.3 mm over the corners

# Too tall for the room over the half board, so the board hangs in its opening, by the switches' own nuts. A switch is on while its lever
# points away from the user: that joins its middle lug, the line, to the one in front, ground. A line that is held high by the controller's
# own pull-up would cost a battery too much while its switch stays on, so weaker resistors hold them, and the firmware leaves its own off
KEYS = tuple(Contact(line, x, y, pulled=True) for line, x, y in (
    (S.GPIO2, LEFT, BACK), (S.SCLK, RIGHT, BACK), (S.MOSI, LEFT, FRONT), (S.GPIO1, RIGHT, FRONT)))
CARRIER = Carrier(
    outline=(-10.0, -13.3, 15.9, 13.3),
    corner=5.0,
    parts={
        **{f"switch-{i}": OnBoard("toggle-mts-102", key.x, key.y, {"1": "GND", "2": key.line}, parts.TOGGLE)
           for i, key in enumerate(KEYS, 1)},
        "connector": OnBoard("port-module-above", -5.7, 0.0,
                             {"GND": "GND", "3V3": "3V3", "GPIO1": S.GPIO1, "GPIO2": S.GPIO2, "MOSI": S.MOSI, "SCLK": S.SCLK,
                              "MISO": S.MISO, "CS": S.MODULE_CS}, parts.PORT_CONNECTOR, turn=-90),
        "pull-up-1": OnBoard("0805-below", 4.9, 6.65, {"1": S.GPIO2, "2": "3V3"}, parts.KNOB_PULL_UP),
        "pull-up-2": OnBoard("0805-below", 7.1, 4.3, {"1": "3V3", "2": S.SCLK}, parts.KNOB_PULL_UP),
        "pull-up-3": OnBoard("0805-below", 4.9, -6.65, {"1": S.MOSI, "2": "3V3"}, parts.KNOB_PULL_UP),
        "pull-up-4": OnBoard("0805-below", 7.1, -4.3, {"1": "3V3", "2": S.GPIO1}, parts.KNOB_PULL_UP),
        "strap-miso": OnBoard("0805-below", -2.4, 8.0, {"1": S.MISO, "2": "3V3"}, parts.STRAP, turn=90),
        "strap-cs": OnBoard("0805-below", -5.7, 8.0, {"1": S.MODULE_CS, "2": "GND"}, parts.STRAP, turn=90),
    },
    wires=(
        Wire(S.SCLK, TRACK, ("F", (-3.8, 5.25), (-3.5, 5.25), (-3.2, 5.55), (-3.2, 8.7), (-2.9, 9.0), (8.85, 9.0), (11.2, 6.65))),
        Wire(S.SCLK, TRACK, ("B", (8.1, 4.3), (10.45, 6.65), (11.2, 6.65))),
        Wire(S.GPIO2, TRACK, ("F", (-3.8, 3.75), (-1.5, 3.75), (1.4, 6.65))),
        Wire(S.GPIO2, TRACK, ("B", (1.4, 6.65), (3.9, 6.65))),
        Wire(S.MOSI, TRACK, ("F", (-3.8, 3.25), (-3.0, 3.25), (-2.2, 2.45), "B", (-2.2, -4.6), (-0.15, -6.65), (1.4, -6.65), (3.9, -6.65))),
        Wire(S.GPIO1, TRACK, ("F", (-3.8, 2.75), (-6.6, 2.75), "B", (-6.6, -8.1), (-5.7, -9.0), (8.85, -9.0), (11.2, -6.65))),
        Wire(S.GPIO1, TRACK, ("B", (8.1, -4.3), (10.45, -6.65), (11.2, -6.65))),
        Wire(S.MISO, TRACK, ("F", (-3.8, 4.75), (-2.9, 4.75), (-2.4, 5.25), "B", (-2.4, 7.0))),
        Wire(S.MODULE_CS, TRACK, ("F", (-3.8, 4.25), (-5.7, 4.25), "B", (-5.7, 7.0))),
        Wire("3V3", TRACK, ("F", (-3.8, 1.25), (-2.9, 1.25), (-2.9, -1.25), (-3.8, -1.25))),
        Wire("3V3", SUPPLY, ("F", (-2.9, 0.0), (-0.8, 0.0), (6.0, 0.0), "B")),
        Wire("3V3", TRACK, ("F", (-0.9, 0.0), (-0.8, 0.0), "B", (-0.8, 8.0), (-1.8, 9.0), (-2.4, 9.0))),
        Wire("3V3", SUPPLY, ("B", (6.0, -6.65), (6.0, 6.65))),
        *(Wire("GND", TRACK, ("F", (-3.8, s * 0.75), (-4.85, s * 0.75), (-5.0, s * 0.9), "B")) for s in (-1, 1)),
        Wire("GND", TRACK, ("B", (-5.7, 9.0), (-5.7, 10.4), "F")),
    ),
    texts=(*(Text("220k", at, "B") for at in ((5.0, 8.4), (7.0, 2.55), (5.0, -8.4), (7.0, -2.55))), Text("1k", (-2.4, 10.3), "B"),
           Text("1k", (-7.6, 8.0), "B")),
)

# Their bodies end in the lid, 1 mm below its top, and a nut on each one's thread holds them and the board
LID, UNDER, TALL = 2.0, 1.0, 9.5
BOARD = -UNDER - TALL
NUT = 4.65                          # over its corners, as a radius: 8 mm across its flats
BUSH, BUSH_TOP = 3.0, 8.6 - UNDER       # its radius, and how far it stands above the lid
LEVER = 10.5
BODY = Body(
    lid_cut=(*(Prism(rectangle((8.3, 13.4), at=(key.x, key.y)), -LID - 1, -UNDER) for key in KEYS),
             *(Cylinder((key.x, key.y), BUSH + 0.15, -LID - 1, 1.0) for key in KEYS)),
    board=BOARD,
    fills=tuple(Prism(rectangle((8.0, 13.0), at=(key.x, key.y)), BOARD, -UNDER) for key in KEYS),
    cable=opening.CABLE,
    metal=tuple(shape for key in KEYS for shape in (
        Cylinder((key.x, key.y), NUT, 0.0, 2.0), Cylinder((key.x, key.y), BUSH, 2.0, BUSH_TOP),
        cone((key.x, key.y), 1.2, BUSH_TOP, 1.5, BUSH_TOP + LEVER))),
)

PLUGIN = Plugin(
    id="switches-4",
    kind=Kind.MODULE,
    title="Four toggle switches",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    keys=KEYS,
    keymap={"base": "@scroll @aim @fn @system"},
    needs=Needs(signals=(S.GPIO1, S.GPIO2, S.MOSI, S.SCLK, S.MISO, S.MODULE_CS), current_ma={"3V3": 0.1}),
    parts=parts.FOR_A_MODULE,
    carrier=CARRIER,
    body=BODY,
    outline=((-3.0, -13.3), (15.9, -13.3), (15.9, 13.3), (-3.0, 13.3)),
    items=(replace(parts.MODULE_CABLE, count=2),),               # one is a spare: its stiff ends get creased
)

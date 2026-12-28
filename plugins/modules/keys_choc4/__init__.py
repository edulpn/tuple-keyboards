from tuple_kb.core import parts
from tuple_kb.core.board import Wire
from tuple_kb.core.carrier import Carrier, OnBoard
from tuple_kb.core.firmware import ModuleKey, Qmk, Zmk
from tuple_kb.core.plugin import Body, Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S
from tuple_kb.core.solids import Prism, rectangle

TRACK = 0.25                        # mm
PITCH = 19.05                       # mm, as the keyboard's own keys
SIDE = PITCH / 2
LEFT, RIGHT, BACK, FRONT = -SIDE, SIDE, SIDE, -SIDE

# Two rows of two. The front pair is turned by half a turn, so all the sockets are at the outside and the cable has the middle. Current
# goes from a column through the switch and its diode to a row. The switches hold the board, so it has no screws
CARRIER = Carrier(
    outline=(-20.0, -18.2, 20.0, 18.2),
    parts={
        "switch-1": OnBoard("choc-hotswap-below", LEFT, BACK, {"S1": S.MOSI, "S2": "KEY1"}, parts.CHOC_SOCKET),
        "switch-2": OnBoard("choc-hotswap-below", RIGHT, BACK, {"S1": "KEY2", "S2": S.SCLK}, parts.CHOC_SOCKET),
        "switch-3": OnBoard("choc-hotswap-below", LEFT, FRONT, {"S1": "KEY3", "S2": S.MOSI}, parts.CHOC_SOCKET, turn=180),
        "switch-4": OnBoard("choc-hotswap-below", RIGHT, FRONT, {"S1": S.SCLK, "S2": "KEY4"}, parts.CHOC_SOCKET, turn=180),
        "diode-1": OnBoard("sod-123-below", -3.4, 5.9, {"A": "KEY1", "K": S.ROW0}, parts.DIODE, turn=90),
        "diode-2": OnBoard("sod-123-below", -1.0, 5.9, {"A": "KEY2", "K": S.ROW0}, parts.DIODE, turn=90),
        "diode-3": OnBoard("sod-123-below", -3.4, -5.9, {"A": "KEY3", "K": S.ROW1}, parts.DIODE, turn=-90),
        "diode-4": OnBoard("sod-123-below", -1.0, -5.9, {"A": "KEY4", "K": S.ROW1}, parts.DIODE, turn=-90),
        "connector": OnBoard("port-module-below", 3.0, 0.0, {"GND": "GND", "ROW0": S.ROW0, "ROW1": S.ROW1, "MOSI": S.MOSI,
                                                             "SCLK": S.SCLK}, parts.PORT_CONNECTOR, turn=90),
    },
    wires=(
        Wire(S.MOSI, TRACK, ("B", (-13.025, 15.525), (-15.975, 15.525), (-18.6, 12.9), (-18.6, -13.0))),
        Wire(S.MOSI, TRACK, ("B", (0.96, 3.25), (2.6, 3.25), "F", (-18.6, 3.25), "B")),
        Wire(S.SCLK, TRACK, ("B", (18.6, 13.325), (18.6, 10.8), "F", (18.6, -12.8), (15.875, -15.525), (15.2, -15.525), "B",
                             (13.025, -15.525))),
        Wire(S.SCLK, TRACK, ("B", (0.96, 5.25), (2.6, 5.25), "F", (18.6, 5.25))),
        Wire(S.ROW0, TRACK, ("B", (-3.4, 4.25), (-1.0, 4.25), (-1.0, 2.7), (-0.05, 1.75), (0.96, 1.75))),
        Wire(S.ROW1, TRACK, ("B", (0.96, 2.25), (2.6, 2.25), "F", (-2.2, 2.25), (-2.2, -4.25), "B")),
        Wire(S.ROW1, TRACK, ("B", (-3.4, -4.25), (-1.0, -4.25))),
        Wire("KEY1", TRACK, ("B", (-1.9, 13.325), (-1.9, 9.05), (-3.4, 7.55))),
        Wire("KEY2", TRACK, ("B", (6.025, 15.525), (1.625, 15.525), (1.0, 14.9), (1.0, 9.55), (-1.0, 7.55))),
        Wire("KEY3", TRACK, ("B", (-6.025, -15.525), (-2.425, -15.525), (-1.9, -15.0), (-1.9, -9.05), (-3.4, -7.55))),
        Wire("KEY4", TRACK, ("B", (1.0, -13.325), (1.0, -9.55), (-1.0, -7.55))),
        *(Wire("GND", TRACK, ("B", (0.96, y), (2.2, y), "F")) for y in (-0.75, 0.75)),
    ),
)

# Choc switches click into 1.3 mm of lid at most (Kailh's drawing CPG135001D01), with room below it for their clips.
# From there to the board they are 2.2 mm deep
PLACES = tuple((x, y) for y in (BACK, FRONT) for x in (LEFT, RIGHT))
HOLE, CLIPS, THIN = 13.9, 15.4, 1.2
EDGE, WIDER = 0.4, HOLE + 0.8
BOARD = -2.2
BODY = Body(
    lid_cut=(*(Prism(rectangle((HOLE, HOLE), at=at), -3.0, 1.0) for at in PLACES),
             *(Prism(rectangle((CLIPS, CLIPS), at=at), -3.0, -THIN) for at in PLACES),
             # the lid is printed on its top, whose first layers come out a little wider than the rest
             *(Prism(rectangle((HOLE, HOLE), at=at), -EDGE, 0.0, top=rectangle((WIDER, WIDER), at=at)) for at in PLACES)),
    board=BOARD,
    fills=tuple(Prism(rectangle((13.6, 13.6), at=at), BOARD, 0.0) for at in PLACES),
    seen=tuple(shape for at in PLACES for shape in (
        Prism(rectangle((15.0, 15.0), 0.5, at), 0.0, 0.8), Prism(rectangle((13.6, 13.6), 0.5, at), 0.8, 2.8),
        Prism(rectangle((17.5, 16.5), 1.5, at), 3.3, 6.3))),
)

PLUGIN = Plugin(
    id="keys-choc4",
    kind=Kind.MODULE,
    title="Four low-profile keys (Choc)",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    keys=tuple(ModuleKey(row, col, x, y) for row, y in ((S.ROW0, BACK), (S.ROW1, FRONT)) for col, x in ((S.MOSI, LEFT), (S.SCLK, RIGHT))),
    keymap={"base": "VolDown VolUp Mute Play", "fn": "Prev Next Home End"},
    needs=Needs(signals=(S.ROW0, S.ROW1, S.MOSI, S.SCLK)),
    parts=parts.FOR_A_MODULE,
    carrier=CARRIER,
    body=BODY,
    outline=((-20.0, -18.2), (20.0, -18.2), (20.0, 18.2), (-20.0, 18.2)),
    items=(parts.MODULE_CABLE, parts.Item("low-profile switch, Kailh Choc V1 (PG1350)", 4), parts.Item("keycap for Choc V1, 1u", 4)),
)

"""Tuple58: the Lily58 key layout (by kata0510, MIT; see NOTICE.md) with a module bay on each half."""
from keyboards.tuple58.keymap import LAYERS
from keyboards.tuple58.wires import WIRES
from tuple_kb.core.board import Hole, Text
from tuple_kb.core.keyboard import Bay, Box, Build, Case, Exit, Key, Keyboard, LidScrew, Place

STAGGER = (0.0, 0.0, 0.25, 0.375, 0.25, 0.125)          # pinky, pinky, ring, middle, index, inner

KEYS = tuple(Key(x=c, y=STAGGER[c] - r, row=r, col=c) for c in range(6) for r in range(4)) + (
    Key(x=2.0, y=-3.98, row=4, col=2),
    Key(x=3.05, y=-4.02, row=4, col=3, rot=-4),
    Key(x=4.1, y=-4.12, row=4, col=4, rot=-10),
    Key(x=5.22, y=-4.55, row=4, col=5, rot=-22, h=1.5),
    Key(x=6.0, y=-3.35, row=4, col=0),          # it and the bay are beside the controller, where every column starts
)

# mm. The bay takes a 43.3 x 40.3 mm trackpad with 1.8 mm around it, right of the inner column and just above the inner
# thumb key; the controller is 2 mm behind it, on the same centre line.
BAY = Box(105.8, -53.2, 152.8, -9.2)
CONTROLLER = Box(120.15, -7.2, 138.45, 26.3)
# through the board under the bay, for a module that is deeper than the room above it, like the trackball. The plate, with the board, can
# move by 0.6 mm to any side
OPENING = Hole((132.2, -31.2), (28.4, 28.8), corner=6.5)

# mm. The strip on the controller's left has the battery's parts at the back and the LED buffer near D8. The one on its
# right has the link, with the jack's mouth at the edge that faces the other half.
PLACES = {
    "battery-switch": Place(112.4, 25.6),
    "battery-socket": Place(112.4, 16.5),
    "jumper-led-bypass": Place(110.4, 9.8, 180),
    "jumper-led-link": Place(106.8, 16.4, 180),
    "jumper-col5": Place(114.2, 9.8, 180),
    "led-buffer": Place(111.4, 5.6),
    "led-buffer-capacitor": Place(105.1, 7.9, -90),
    "led-resistor": Place(111.4, 1.6),
    "jumper-rhs": Place(134.4, -13.4),
    "jumper-5v": Place(142.6, 24.8),
    "link-fuse": Place(147.6, 23.2, 180),
    "link-jack": Place(146.7, 13.6, 90),
    "link-resistor-tx": Place(143.4, 14.9, 180),
    "link-resistor-rx": Place(143.4, 10.9, 180),
    "link-capacitor-tx": Place(143.4, 18.2),
    "link-capacitor-rx": Place(143.4, 6.7),
    "link-surge-tx": Place(148.7, 3.3),
    "link-surge-rx": Place(148.7, 6.9),
    "module-fuse": Place(106.2, 23.2, -90),
    "reset-button": Place(147.4, -5.0),
    "module-connector": Place(112.0, -31.2, 90),
}

# the strip with the controller, the bay below it, down to the inner thumb key
OUTLINE = (Box(95.0, -55.0, 152.8, 26.8),)


# rows go round the controller's right side, the first one outermost; columns come up below their pins. The upper three first
# go down, clear of the nRF52840's antenna; the next three go up, over the bay's opening. The rest go round it, in `wires`
EXITS = {
    "row0": Exit("D21", 140.9, 106.5, -10.8), "row1": Exit("D18", 140.25, 105.3, -14.48),
    "col0": Exit("D14", 138.95, 105.9, -11.45), "col1": Exit("D9", 121.68, 105.3, -12.1),
    "col2": Exit("B1", 124.22, 105.78, -15.11), "col3": Exit("B2", 126.76, 106.26, -15.74),
}

# M2 screws into the plate, which ends at the bay. The outer columns have no room for one
# between their keys: there the board hangs on its switches
SCREWS = ((35.0, -65.0), (59.5, -64.5), (97.5, -70.0), (100.5, 21.5))


def _both(text: str, x: float, y: float, size: float = 1.0, turn: float = 0.0) -> tuple[Text, Text]:
    """The same words on both faces, as either one can be up."""
    return tuple(Text(text, (x, y), face, size, turn) for face in "FB")


TEXTS = (
    Text("(tuple)", (150.1, -34.0), "F", 2.6, 90, bare=True),
    Text("(tuple)", (150.1, -34.0), "B", 2.6, 90, bare=True),
    # each beside its part, and clearly nearer to it than to any other: a check compares them
    *_both("5V", 139.9, 25.3), *_both("RHS", 137.4, -13.4), *_both("BYPASS", 108.4, 11.87), *_both("LINK", 103.2, 15.4),
    *_both("COL5", 116.6, 11.4),
    *_both("560p", 142.0, 19.92), *_both("680", 139.8, 14.9), *_both("680", 139.8, 11.0), *_both("560p", 143.1, 8.45),
    *_both("FUSE", 148.6, 25.7), *_both("FUSE", 105.1, 19.6), *_both("TVS", 148.7, 1.9), *_both("TVS", 148.7, 5.4),
    *_both("330", 111.4, 0.1), *_both("100n", 105.75, 4.0, turn=90),
    *_both("RESET", 147.4, -8.7), *_both("BATTERY", 112.4, 20.8),
    # above the holes for a socket on that face, where the socket doesn't cover them
    Text("+", (110.4, 19.1), "F", 1.2), Text("-", (112.4, 19.1), "F", 1.2),
    Text("+", (114.4, 19.1), "B", 1.2), Text("-", (112.4, 19.1), "B", 1.2),
    *_both("ON", 103.4, 24.0),                  # where the battery switch's lever points to
    # inside the controller's outline, for whoever measures there before it goes in
    *_both("D1", 123.9, 22.24), *_both("D0", 123.9, 19.7), *_both("GND", 124.4, 17.16),
    # Swift on the lhs's upper face, Kotlin on the rhs's, Haskell on both: a keyboard is a pair of halves
    Text("typealias Keyboard =", (75.0, -63.1), "F"), Text("(lhs: Half, rhs: Half)", (75.0, -64.85), "F"),
    Text("fun keyboard(lhs: Half, rhs: Half)", (75.0, -63.1), "B"), Text("= lhs to rhs", (75.0, -64.85), "B"),
    *_both("edulpn · rev 1 · 2026", 75.0, -66.55), *_both("layout: Lily58 by kata0510", 75.0, -68.25),
    *_both("(,) <$> lhs <*> rhs", 47.7, -65.3),
    *_both("Tuple58", 129.0, -46.95, 1.4),
    *(Text(f"{half} → {what} on this side", (129.0, y), face) for face, halves in (("F", ("lhs", "rhs")), ("B", ("rhs", "lhs")))
      for half, what, y in zip(halves, ("switches", "sockets"), (-49.0, -50.5), strict=True)),
    *_both("RAW", 134.2, 22.24), *_both("GND", 134.2, 19.7), *_both("VCC", 134.2, 14.62),
)


def _led_order() -> tuple[int, ...]:
    """Down one column after the other, thumb keys included, away from the controller; the inner thumb key comes last."""
    at = {(k.row, k.col): i for i, k in enumerate(KEYS)}
    return (*(at[position] for col in range(5, -1, -1) for position in sorted(at) if position[1] == col and position != (4, 0)), at[4, 0])


KEYBOARD = Keyboard(
    id="tuple58",
    title="Tuple58",
    switch="mx-hotswap",
    matrix="direct-5x6",
    keys=KEYS,
    controller=CONTROLLER,
    places=PLACES,
    outline=OUTLINE,
    led_order=_led_order(),
    exits=EXITS,
    apart=frozenset({(4, 0)}),
    screws=SCREWS,
    texts=TEXTS,
    wires=WIRES,
    case=Case(
        tent=6.0,
        plate_ends=104.8,
        lid_screws=(LidScrew((117.0, 27.3), lid=-90), LidScrew((151.5, 26.5), lid=-135), LidScrew((153.3, -3.0), lid=180),
                    LidScrew((153.0, -53.4), lid=135, notch=False), LidScrew((134.0, -55.5), lid=90, notch=False)),
        pillars=((107.0, -20.0), (147.0, -46.0), (142.8, 2.0)),
        battery=(127.0, -31.2),
        feet=((-4.0, -68.0), (-4.0, 6.0), (92.0, -102.0), (150.0, -56.0), (150.0, 24.0)),       # the third under the thumb keys
    ),
    bays={"inner": Bay(BAY, opening=OPENING)},
    builds={
        f"{name}{suffix}": Build(**parts, modules={"lhs": {"inner": "knob-ec11"}, "rhs": {"inner": module}})
        for suffix, module in (("", "trackpad-tps43"), ("-trackball", "trackball-34"))
        for name, parts in (("wired", dict(controller="rp2040-ce", link="usb-c")),
                            ("wired-rgb", dict(controller="rp2040-ce", link="usb-c", lighting="sk6812-mini-e")),
                            ("wireless", dict(controller="nice-nano", link="ble", power="lipo-500")))
    },
    layers=LAYERS,
)

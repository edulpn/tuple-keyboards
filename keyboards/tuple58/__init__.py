"""Tuple58: the Lily58 key layout (by kata0510, MIT; see NOTICE.md) with a module bay on each half."""
from tuple_kb.core.keyboard import Bay, Box, Build, Key, Keyboard

STAGGER = (0.0, 0.0, 0.25, 0.375, 0.25, 0.125)          # pinky, pinky, ring, middle, index, inner

KEYS = tuple(Key(x=c, y=STAGGER[c] - r, row=r, col=c) for c in range(6) for r in range(4)) + (
    Key(x=2.0, y=-3.98, row=4, col=2),
    Key(x=3.05, y=-4.02, row=4, col=3, rot=-4),
    Key(x=4.1, y=-4.12, row=4, col=4, rot=-10),
    Key(x=5.22, y=-4.55, row=4, col=5, rot=-22, h=1.5),
    Key(x=6.0, y=-3.35, row=4, col=0),          # it and the bay are beside the controller, where every column starts
)

# mm. The bay takes a 43 x 40 mm trackpad with 2 mm around it, right of the inner column and just above the inner
# thumb key; the controller is 2 mm behind it, on the same centre line.
BAY = Box(105.8, -53.2, 152.8, -9.2)
CONTROLLER = Box(120.15, -7.2, 138.45, 26.3)

KEYBOARD = Keyboard(
    id="tuple58",
    title="Tuple58",
    switch="mx-hotswap",
    matrix="direct-5x6",
    keys=KEYS,
    controller=CONTROLLER,
    bays={"inner": Bay(BAY, button=(4, 1))},
    builds={
        "wired": Build(controller="rp2040-ce", link="usb-c"),
        "wired-rgb": Build(controller="rp2040-ce", link="usb-c", lighting="sk6812-mini-e"),
        "wireless": Build(controller="nice-nano", link="ble", power="lipo-500"),
    },
    modules={"lhs": {"inner": "knob-ec11"}, "rhs": {"inner": "trackpad-tps43"}},
)

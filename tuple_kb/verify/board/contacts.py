"""Where the real parts' contacts are, written down apart from our footprints, so that one mistake can't hide in both.

The tests hold them against KiCad's own library.
Positions are in mm from the part's centre as our board places it, seen from above the part, with x to the right and y up.
"""
from collections.abc import Mapping
from dataclasses import dataclass

XY = tuple[float, float]


@dataclass(frozen=True)
class Fitted:
    contacts: tuple[tuple[str, XY], ...]
    side: str                   # "up": on the face that is up on its half, "down": under it, "holes": the same holes on both halves
    through: bool = False       # its contacts go through the board, so either face will do


def _row(names, x0: float, step: float, y: float) -> tuple[tuple[str, XY], ...]:
    return tuple((name, (round(x0 + i * step, 3), y)) for i, name in enumerate(names))


_LEFT = ("D1", "D0", "GND", "GND", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9")
_RIGHT = ("RAW", "GND", "RST", "VCC", "D21", "D20", "D19", "D18", "D15", "D14", "D16", "D10")
_SIDES = tuple((name, (x, round(27.94 - 2.54 * i, 3))) for x, names in ((-7.62, _LEFT), (7.62, _RIGHT)) for i, name in enumerate(names))
_JACK_ROW = (("GND", 0.0), ("5V", 0.85), ("D+", 2.55), ("D-", 3.4), ("5V", 5.1), ("GND", 5.95))       # mm from contact 1

FITTED: Mapping[str, Fitted] = {
    # the two Pro Micro boards go component side up on the lhs and down on the rhs: the same pins in the same holes
    "rp2040-ce": Fitted((*_SIDES, *_row(("B1", "B2", "B3", "B4", "B5"), -5.08, 2.54, 0.0)), "holes", True),
    "nice-nano-v2": Fitted((*_SIDES, *_row(("M1", "M2", "M3"), -5.08, 2.54, 5.08)), "holes", True),
    # Kailh's socket seen from its own top, under the board: the switch's two pins, and the metal tabs beside them
    "mx-hotswap-socket": Fitted((("a", (-6.35, 5.08)), ("b", (7.085, 2.54))), "down"),
    # it goes by its stripe, which is printed at the same end on both faces
    "1n4148w": Fitted((("K", (-1.65, 0.0)), ("A", (1.65, 0.0))), "holes"),
    # SK6812 MINI-E rev. 02, under the board: 1 VDD, 2 DOUT, 3 GND, 4 DIN
    "sk6812-mini-e": Fitted((("VDD", (2.775, -4.3)), ("DOUT", (2.775, -5.8)), ("GND", (-2.775, -5.8)), ("DIN", (-2.775, -4.3))), "down"),
    # TI SCLS743, DBV package, from above: 1 NC, 2 A, 3 GND down the left side, 4 Y and 5 VCC up the right one
    "sn74lv1t34": Fitted((("A", (-1.35, 0.0)), ("GND", (-1.35, -0.95)), ("Y", (1.35, -0.95)), ("VCC", (1.35, 0.95))), "down"),
    # GCT USB4085, from above with its mouth at -y: A1 to A12 in the back row, B1 to B12 in the front one
    "usb-c-jack": Fitted((
        *((name, (round(x - 2.975, 3), 0.0)) for name, x in _JACK_ROW), *((name, (round(2.975 - x, 3), -1.35)) for name, x in _JACK_ROW),
    ), "up", True),
    # Hirose FH12, contacts down, from above with the cable at -y: 1 to 12 from the left
    "vik-fpc-12": Fitted(_row(
        ("3V3", "GND", "SDA", "SCL", "LED", "5V", "GPIO1", "MOSI", "GPIO2", "CS", "MISO", "SCLK"), -2.75, 0.5, 2.038), "up"),
    # C&K JS202011AQN, from above with the lever at +y: two poles, each with its common in the middle
    "slide-switch": Fitted((*_row(("end", "common", "other end"), -2.5, 2.5, 0.0), *_row(("end", "common", "other end"), -2.5, 2.5, -3.3)),
                           "up", True),
    # 6 mm button: the contacts above each other are apart, those beside each other are joined inside
    "button-6mm": Fitted((("a", (-3.25, 2.25)), ("a", (3.25, 2.25)), ("b", (-3.25, -2.25)), ("b", (3.25, -2.25))), "up", True),
}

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
    hole: float = 0.0           # mm: how wide its maker, or KiCad's library, has the holes for them


def _down(names, x: float, y: float) -> tuple[tuple[str, XY], ...]:
    """A column of contacts 1.78 mm apart, from the front to the back."""
    return tuple((name, (x, round(y + 1.78 * i, 4))) for i, name in enumerate(names))


def _row(names, x0: float, step: float, y: float) -> tuple[tuple[str, XY], ...]:
    return tuple((name, (round(x0 + i * step, 3), y)) for i, name in enumerate(names))


_LEFT = ("D1", "D0", "GND", "GND", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9")
_RIGHT = ("RAW", "GND", "RST", "VCC", "D21", "D20", "D19", "D18", "D15", "D14", "D16", "D10")
_SIDES = tuple((name, (x, round(27.94 - 2.54 * i, 3))) for x, names in ((-7.62, _LEFT), (7.62, _RIGHT)) for i, name in enumerate(names))
_JACK_ROW = (("GND", 0.0), ("5V", 0.85), ("D+", 2.55), ("D-", 3.4), ("5V", 5.1), ("GND", 5.95))       # mm from contact 1

FITTED: Mapping[str, Fitted] = {
    # the two Pro Micro boards go component side up on the lhs and down on the rhs: the same pins in the same holes
    "rp2040-ce": Fitted((*_SIDES, *_row(("B1", "B2", "B3", "B4", "B5"), -5.08, 2.54, 0.0)), "holes", True, 1.0),
    "nice-nano-v2": Fitted((*_SIDES, *_row(("M1", "M2", "M3"), -5.08, 2.54, 5.08)), "holes", True, 1.0),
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
    ), "up", True, 0.4),
    # Hirose FH12, contacts down, from above with the cable at -y: 1 to 22 from the left
    "port-fpc-22": Fitted(_row(
        ("AUX", "COL1", "ROW3", "ROW2", "ROW4", "SDA", "SCL", "LED", "3V3", "GND", "RAW",
         "RAW", "GND", "3V3", "ROW0", "ROW1", "GPIO1", "MOSI", "GPIO2", "CS", "MISO", "SCLK"), -5.25, 0.5, 2.038), "up"),
    # C&K JS202011AQN, from above with the lever at +y: two poles, each with its common in the middle
    "slide-switch": Fitted((*_row(("end", "common", "other end"), -2.5, 2.5, 0.0), *_row(("end", "common", "other end"), -2.5, 2.5, -3.3)),
                           "up", True, 0.9),
    # two that work either way round, on pads on the face that is up: Nexperia PESD5V0U1BA, SOD-323, and a fuse in 1206
    "pesd5v0u1ba": Fitted((("1", (-1.25, 0.0)), ("2", (1.25, 0.0))), "holes"),
    "smd1206p050tf": Fitted((("1", (-1.5, 0.0)), ("2", (1.5, 0.0))), "holes"),
    # 6 mm button: the contacts above each other are apart, those beside each other are joined inside
    "button-6mm": Fitted((("a", (-3.25, 2.25)), ("a", (3.25, 2.25)), ("b", (-3.25, -2.25)), ("b", (3.25, -2.25))), "up", True, 1.1),
}

# mm: how wide holes have to be, for the battery's socket and for the parts on a module's board that go through it: how wide, and for flat
# pins how large these are
BATTERY_HOLE = 0.75                     # JST's PH socket
MODULE_HOLES: Mapping[str, float | tuple[float, float]] = {
    "knob-ec11": 1.0, "knob-oled": 1.0, "trackball-34": 0.7, "trackpad-tps43": 0.9, "sliders-4": 1.2,
    "screen-13": 1.0, "own-controller": 1.0, "switches-4": (2.0, 0.8)}

_ADAPTER = (*_row(("RAW", "GND", "gpio1", "3V3", "scl", "sda"), 5.35, 2.54, 14.4), ("miso", (7.9, 11.1)), ("3V3", (7.9, 9.1)))

# What has to be where on a module's own board, seen from above, from the middle of the bay
MODULES: Mapping[str, tuple[tuple[str, XY], ...]] = {
    # Alps EC11E with a switch, from above: A, C and B on the left, C in the middle; the switch's two pins on the right
    "knob-ec11": (("gpio1", (-7.5, 2.5)), ("GND", (-7.5, 0.0)), ("gpio2", (-7.5, -2.5)), ("col1", (7.0, -2.5)), ("BUTTON", (7.0, 2.5)),
                  # and its diode under the board: the stripe, where the current leaves, at the row
                  ("row4", (1.55, 8.2)), ("BUTTON", (4.85, 8.2)),
                  # the resistor that says what it is
                  ("miso", (7.9, 8.6)), ("GND", (7.9, 10.6))),
    # the same encoder at the back, from its shaft at (0, 7.5); its diode's stripe towards the cable; the resistor that says what
    # it is; and the pads for the screen's wires, by the names printed beside them
    "knob-oled": (("gpio1", (-7.5, 10.0)), ("GND", (-7.5, 7.5)), ("gpio2", (-7.5, 5.0)), ("col1", (7.0, 5.0)), ("BUTTON", (7.0, 10.0)),
                  ("row4", (11.5, 9.85)), ("BUTTON", (11.5, 13.15)), ("module-cs", (9.4, 9.0)), ("GND", (9.4, 11.0)),
                  ("GND", (-12.0, -6.6)), ("3V3", (-9.46, -6.6)), ("scl", (-6.92, -6.6)), ("sda", (-4.38, -6.6))),
    # Kailh's socket for Choc, from below the board: the two pads 12 mm apart, for each key and, in front, turned by half a turn; then
    # the two resistors that say what it is
    "keys-choc4": (("GND", (-13.02, 15.52)), ("gpio2", (-1.02, 13.32)), ("sclk", (6.03, 15.52)), ("GND", (18.03, 13.32)),
                   ("mosi", (-6.03, -15.52)), ("GND", (-18.03, -13.32)), ("GND", (13.02, -15.52)), ("gpio1", (1.02, -13.32)),
                   ("module-cs", (-7.0, -0.5)), ("GND", (-5.0, -0.5)), ("miso", (-12.5, -0.5)), ("GND", (-10.5, -0.5))),
    # PixArt's datasheet r2.4, figures 1 and 5, turned over: pins 1 to 8 without 4 on the left, 16 to 9 on the right, from the front
    "trackball-34": (*(pin for pin in _down("+VCSEL miso sclk - module-cs 3V0 gpio2 gpio1".split(), -2.45, -3.18) if pin[0] != "-"),
                     *_down("-VCSEL -VCSEL 1V8 CN CP GND +VCSEL VCP".split(), 8.25, -2.29)),
    # the adapter's holes for wires, by the names printed beside them, and its resistor that makes the firmware ask by address
    "screen-13": _ADAPTER, "own-controller": _ADAPTER,
    # ams' AS5600, data sheet v1-06, figures 3 and 38, from above and turned round, so pin 1 is in front on the right: both supplies, ground
    # on 4 and on DIR, which is 8, SDA on 6, SCL on 7
    "dial-as5600": (("3V3", (5.375, -1.905)), ("3V3", (5.375, -0.635)), ("GND", (5.375, 1.905)), ("sda", (0.425, 0.635)),
                    ("scl", (0.425, -0.635)), ("GND", (0.425, -1.905)), ("miso", (-1.7, 5.4)), ("3V3", (0.3, 5.4))),
    # Yuen Fung's drawing of its MT-0-102: three lugs 4.7 mm apart, the line on the middle one and ground on the one in front. Then the two
    # resistors that say what it is
    "switches-4": (*(contact for net, x, y in (("gpio2", 1.4, 6.65), ("sclk", 11.2, 6.65), ("mosi", 1.4, -6.65), ("gpio1", 11.2, -6.65))
                     for contact in ((net, (x, y)), ("GND", (x, y - 4.7)))),
                   ("miso", (-2.4, 7.0)), ("3V3", (-2.4, 9.0)), ("module-cs", (-5.7, 7.0)), ("GND", (-5.7, 9.0))),
    # Bourns' PTA1543 from above, its lever's way going up: 1, the near end, 2 beside it on the right, the wiper, and 3 at the far end. TI's
    # ADS1115 in VSSOP-10, SBAS444E figure 4-2, under the board: ADDR, GND, AIN0 and AIN1 on the right from the back, SCL, SDA, VDD, AIN3
    # and AIN2 on the left
    "sliders-4": (*(contact for i, x in enumerate((-15.9, -5.3, 5.3, 15.9)) for contact in (
                      ("GND", (x - 1.75, -14.25)), (f"AIN{i}", (x + 1.75, -14.25)), ("3V3", (x - 1.75, 14.25)))),
                  ("GND", (-6.9, 1.0)), ("GND", (-6.9, 0.0)), ("AIN0", (-6.9, -0.5)), ("AIN1", (-6.9, -1.0)),
                  ("scl", (-11.1, 1.0)), ("sda", (-11.1, 0.5)), ("3V3", (-11.1, 0.0)), ("AIN3", (-11.1, -0.5)), ("AIN2", (-11.1, -1.0)),
                  ("miso", (-2.0, 6.0)), ("3V3", (-4.0, 6.0))),
    # Azoteq's datasheet v1.06, table 2.1 and figure 2.1, turned over: RDY, NRST, GND, VDDHI, SCL, SDA
    "trackpad-tps43": _row(("gpio1", "gpio2", "GND", "3V3", "scl", "sda"), 6.7, 2.0, -14.4),
}

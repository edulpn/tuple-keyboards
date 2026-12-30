"""The copper and holes each part needs, so that it fits both ways up.

Coordinates are the footprint's own, seen from face F: x to the right, y up, in mm. The lhs takes its parts with face F
up, the rhs is the same board turned over with face B up. A through-hole part finds its nets either way when its holes
are their own mirror image. A surface-mount part gets one set of pads per face, the second one mirrored.

Sizes are from KiCad 10's libraries (named at each footprint) and Compose's boards.
"""
import math
from collections.abc import Mapping
from dataclasses import replace

from tuple_kb.core.board import XY, Footprint, Hole, Pad

VIA = ((0.66, 0.66), (0.3, 0.3))                    # copper, drill: a ring of 0.18 mm, the least that JLCPCB wants of a part's hole


def _mirrored(face_b: tuple[Pad, ...]) -> tuple[Pad, ...]:
    """Pads given for a part under the lhs, and the same part's pads on the face that is under the rhs."""
    other = {"F": "B", "B": "F"}
    return face_b + tuple(Pad(p.name, (-p.at[0], p.at[1]), p.size, other[p.faces], p.drill, p.round) for p in face_b)


def _marks(*face_b: tuple[XY, ...]) -> tuple[tuple[str, tuple[XY, ...]], ...]:
    """Printed lines for a part under the lhs, and their mirror images for the rhs."""
    return tuple((face, tuple((side * x, y) for x, y in line)) for face, side in (("B", 1), ("F", -1)) for line in face_b)


def _two_ends(name: str, pads: XY, size: XY, body: XY, ends: tuple[str, str] = ("1", "2")) -> Footprint:
    """A surface-mount part with two ends: pads on both faces, `pads[0]` apart and joined through the board just past
    each one, where no solder paste goes."""
    out = []
    for end, side in zip(ends, (-1, 1), strict=True):
        out += [Pad(end, (side * pads[0] / 2, 0), size, face) for face in "FB"]
        out.append(Pad(end, (side * (pads[0] / 2 + size[0] / 2 + pads[1]), 0), VIA[0], drill=VIA[1], round=True))
    return Footprint(name, tuple(out), bodies=(((-body[0] / 2, -body[1] / 2, body[0] / 2, body[1] / 2), "down"),))


# ---------------------------------------------------------------- one per key, around the switch's centre
_PIN_1, _PIN_2 = (2.54, 5.08), (3.81, 2.54)         # the socket's two posts, each meeting the other's mirror image
MX_HOTSWAP = Footprint(
    "mx-hotswap-both-faces",
    _mirrored((Pad("DIODE", (6.35, 5.08), (2.2, 2.0), "B"), Pad("COL", (-7.085, 2.54), (2.55, 2.5), "B"))),
    holes=(Hole((0, 0), (4.0, 4.0)), Hole((-5.08, 0), (1.75, 1.75)), Hole((5.08, 0), (1.75, 1.75)),
           *(Hole((side * (_PIN_1[0] + _PIN_2[0]) / 2, (_PIN_1[1] + _PIN_2[1]) / 2),
                  (math.dist(_PIN_1, _PIN_2) + 3.05, 3.05), side * math.degrees(math.atan2(-2.54, 1.27))) for side in (1, -1))),
    bodies=(((-7.0, 0.6, 7.0, 7.2), "down"), ((-7.0, -7.0, 7.0, 7.0), "up")),         # the socket, the switch
)
# Kailh's CPG135001S30 under one face, for the first Choc switches (PG1350). From kiswitch's SW_Hotswap_Kailh_Choc_V1, its y turned round
CHOC_HOTSWAP_BELOW = Footprint(
    "choc-hotswap-below",
    (Pad("S1", (-3.5, 6.0), (2.55, 2.5), "B"), Pad("S2", (8.5, 3.8), (2.55, 2.5), "B")),
    holes=(Hole((0, 0), (3.45, 3.45)), Hole((-5.5, 0), (1.9, 1.9)), Hole((5.5, 0), (1.9, 1.9)),
           Hole((0, 5.9), (3.05, 3.05)), Hole((5.0, 3.8), (3.05, 3.05))),
    bodies=(((-2.3, 1.4, 7.6, 8.3), "down"), ((-6.9, -6.9, 6.9, 6.9), "up")),       # the socket, the switch
)
SK6812_MINI_E = Footprint(                          # shines up through its cutout, into the switch
    "sk6812-mini-e-both-faces",
    _mirrored(tuple(Pad(name, (x * 2.775, y * 0.75 - 5.05), (1.35, 0.82), "B")
                    for name, x, y in (("VDD", -1, 1), ("DOUT", -1, -1), ("GND", 1, -1), ("DIN", 1, 1)))),
    holes=(Hole((0, -5.05), (3.6, 3.2), corner=0.5),),
    bodies=(((-3.5, -6.65, 3.5, -3.45), "down"),),
    marks=_marks(((3.8, -5.4), (3.8, -6.6), (2.6, -6.6))),      # round the ground pad
)
DIODE = replace(_two_ends("sod-123-both-faces", (3.3, 0.15), (1.2, 1.4), (3.9, 1.8), ("K", "A")),       # D_SOD-123
                marks=tuple((face, ((-0.7, -0.7), (-0.7, 0.7))) for face in "FB"))                      # the cathode's stripe
DIODE_BELOW = Footprint(                           # for boards that aren't turned over
    "sod-123-below", tuple(Pad(end, (x, 0), (1.2, 1.4), "B") for end, x in (("K", -1.65), ("A", 1.65))),
    bodies=(((-1.95, -0.9, 1.95, 0.9), "down"),), marks=(("B", DIODE.marks[1][1]),))

# ---------------------------------------------------------------- the controller, USB end at +y
_LEFT = ("D1", "D0", "GND", "GND", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9")
_RIGHT = ("RAW", "GND", "RST", "VCC", "D21", "D20", "D19", "D18", "D15", "D14", "D16", "D10")
SOCKET_ROW, PITCH = 7.62, 2.54


def _socket_holes() -> Mapping[str, tuple[XY, ...]]:
    """Every hole of the controller by pin name, from the middle between D9 and D10."""
    out: dict[str, tuple[XY, ...]] = {}
    for x, names in ((-SOCKET_ROW, _LEFT), (SOCKET_ROW, _RIGHT)):
        for i, name in enumerate(names):
            out[name] = (*out.get(name, ()), (x, (len(names) - 1 - i) * PITCH))
    d7 = out["D7"][0]
    for n in range(5):
        out[f"B{n + 1}"] = ((-SOCKET_ROW + (n + 1) * PITCH, 0.0),)
    for n in range(3):                              # the nice!nano's, then its clone's (docs/controllers.md)
        out[f"M{n + 1}"] = ((d7[0] + (n + 1) * PITCH, d7[1]), (d7[0] + 3.08 + n * PITCH, d7[1] - 1.985))
    return out


SOCKET_HOLES = _socket_holes()
PRO_MICRO = Footprint(
    "pro-micro-extra-pins",
    tuple(Pad(name, at, (1.6, 1.6), drill=(1.0, 1.0), round=True) for name, holes in SOCKET_HOLES.items() for at in holes),
    bodies=(((-9.15, -1.5, 9.15, 32.0), "up"),),
)

# ---------------------------------------------------------------- the link
_USB_C = {"GND": (0.0, 5.95), "5V": (0.85, 5.1), "D+": (2.55,), "D-": (3.4,)}       # contacts A1 to A12, by position
USB4085 = Footprint(                                # USB_C_Receptacle_GCT_USB4085; its mouth at -y
    "usb-c-gct-usb4085",
    (*(Pad(name, (x - 2.975, 0), (0.7, 0.7), drill=(0.4, 0.4), round=True) for name, xs in _USB_C.items() for x in xs),
     *(Pad(name, (2.975 - x, -1.35), (0.7, 0.7), drill=(0.4, 0.4), round=True) for name, xs in _USB_C.items() for x in xs),
     *(Pad("", (side * x, y), (0.7, 0.7), drill=(0.4, 0.4), round=True) for side in (1, -1) for x, y in ((1.275, 0), (1.275, -1.35))),
     *(Pad("GND", (side * 4.325, y), (1.05, h + 0.45), drill=(0.6, h), round=True)
       for side in (1, -1) for y, h in ((-4.36, 1.4), (-0.98, 2.1)))),
    bodies=(((-4.475, -8.61, 4.475, 0.56), "up"),),
    clearance=0.15,
)
ALONG = tuple(((-1.3, y), (1.3, y)) for y in (-0.95, 0.95))       # along both sides of an 0805, which shows which way it lies
CHIP_0805_BELOW = Footprint(                        # for boards that aren't turned over
    "0805-below", tuple(Pad(end, (x, 0), (1.2, 1.4), "B") for end, x in (("1", -1.0), ("2", 1.0))),
    bodies=(((-1.7, -0.8, 1.7, 0.8), "down"),),
    marks=tuple(("B", line) for line in ALONG),
)
CHIP_0805_ABOVE = replace(CHIP_0805_BELOW, id="0805-above", bodies=((CHIP_0805_BELOW.bodies[0][0], "up"),),
                          marks=(),
                          pads=tuple(replace(pad, faces="F") for pad in CHIP_0805_BELOW.pads))
CHIP_0805_ABOVE_LINED = replace(CHIP_0805_ABOVE, id="0805-above-lined", marks=(("F", ALONG[0]),))        # one side, where it is tight
CHIP_0805 = _two_ends("0805-both-faces", (2.0, 0.15), (1.2, 1.4), (3.4, 1.6))        # R_0805_2012Metric_HandSolder
CHIP_1206 = _two_ends("1206-both-faces", (3.12, 0.15), (1.33, 1.8), (4.6, 2.0))      # C_1206_3216Metric_Pad1.33x1.80mm_HandSolder
SURGE = _two_ends("sod-323-both-faces", (2.5, 0.15), (1.0, 1.0), (3.1, 1.6))         # D_SOD-323_HandSoldering
FUSE_1812 = _two_ends("fuse-1812-both-faces", (4.45, 0.15), (1.3, 3.4), (5.9, 3.6))  # Fuse_1812_4532Metric_HandSolder

# ---------------------------------------------------------------- battery, buttons, module, LEDs' buffer, jumpers
JST_PH = Footprint(                                 # JST_PH_B2B-PH-K with a third hole: the socket goes in one pair
    "jst-ph-2-both-ways",
    tuple(Pad(name, (x, 0), (1.2, 1.75), drill=(0.75, 0.75), round=True) for name, x in (("+", -2.0), ("-", 0.0), ("+", 2.0))),
    bodies=(((-3.95, -2.8, 3.95, 1.7), "down"),),    # beside the battery: with its plug it is too tall for the upper face
    # its outline in the pair for each face, further from the pins on the side with the slots; open where the third hole is
    marks=_marks(((-1.95, -1.3), (-1.95, -2.8), (3.95, -2.8), (3.95, 1.7), (-1.95, 1.7), (-1.95, 1.3))),
)
SLIDE_SWITCH = Footprint(                           # SW_CK_JS202011AQN_DPDT_Angled, both poles side by side; its lever at +y
    "slide-switch",
    tuple(Pad(name, (x, y), (1.4, 1.4), drill=(0.9, 0.9), round=True) for y in (0.0, -3.3)
          for name, x in (("1", -2.5), ("2", 0.0), ("3", 2.5))),
    bodies=(((-4.5, -3.65, 4.5, 2.35), "up"),),
)
BUTTON_6MM = Footprint(                             # SW_PUSH_6mm
    "button-6mm",
    tuple(Pad(name, (x, y), (2.0, 2.0), drill=(1.1, 1.1), round=True) for x in (-3.25, 3.25) for name, y in (("1", 2.25), ("2", -2.25))),
    bodies=(((-3.25, -3.0, 3.25, 3.0), "down"),),    # pressed through a hole in the bottom of the case
)
# The module port, docs/port.md: a 22-pin 0.5 mm FPC connector (Hirose FH12-22S-0.5SH), cable at -y. The pads are also right for its
# low-cost equals. On the half board it is on both faces, contacts 1 to 22 from the left on each
PORT_ORDER = ("AUX", "COL1", "ROW3", "ROW2", "ROW4", "SDA", "SCL", "LED", "3V3", "GND", "RAW",
              "RAW", "GND", "3V3", "ROW0", "ROW1", "GPIO1", "MOSI", "GPIO2", "CS", "MISO", "SCLK")
_PORT_PADS = (*((name, -5.25 + i * 0.5, 2.038, (0.28, 1.25)) for i, name in enumerate(PORT_ORDER)),
              *(("", side * 7.1, -0.79, (1.9, 2.2)) for side in (-1, 1)))
_PORT_BODY = (-8.0, -4.3, 8.0, 2.7)
# the metal behind the housing, by JUSHUO's drawing of AFC01: it ends 0.3 mm inside a full pad. XUNPU's drawing doesn't give its legs'
# length, and Hirose's hasn't been compared
PORT_LEGS = (-5.35, 1.61, 5.35, 2.36)
PORT = Footprint(
    "port-both-faces",
    tuple(Pad(name, (side * x, y), size, face) for face, side in (("F", 1), ("B", -1)) for name, x, y, size in _PORT_PADS),
    bodies=((_PORT_BODY, "up"),),
)
# a module's side: the same connector with the signals the other way round, as the cable turns them back. Here under the board,
# contacts seen from above
PORT_MODULE = Footprint(
    "port-module-below", tuple(Pad(name, (x, y), size, "B") for name, x, y, size in _PORT_PADS),
    bodies=((_PORT_BODY, "down"),),
)
# the same on top of a board that hangs lower than the half board: the cable comes from the left, and has turned twice. Its pads are
# shorter, and RAW's most of all, away from the sensor's pins that are soldered by hand beside them
PORT_MODULE_ABOVE = Footprint(
    "port-module-above", tuple(
        replace(pad, at=(-pad.at[0], pad.at[1] - less / 2), faces="F", size=(pad.size[0], pad.size[1] - less))
        for pad in PORT_MODULE.pads for less in ({"": 0.0, "RAW": 0.5}.get(pad.name, 0.25),)),
    bodies=((_PORT_BODY, "up"),))
PMW3610 = Footprint(                                # PMW3610DM-SUDU with its lens, from the side it looks to, about its optical middle
    "pmw3610-below",
    tuple(Pad(name, (x, y + 1.78 * i), (1.1, 1.1), drill=(0.7, 0.7), round=True) for x, y, names in (
        (-5.35, -3.18, ("+VCSEL", "SDIO", "SCLK", "", "NCS", "VDDIO", "NRESET", "MOTION")),         # pins 1 to 8
        (5.35, -2.29, ("-VCSEL", "XYLASER", "VDD", "CN", "CP", "GND", "PASS_T", "VCP")),            # pins 16 to 9
    ) for i, name in enumerate(names)),
    holes=(Hole((0.0, 2.52), (8.6, 16.96), corner=0.5),),
    bodies=(((-5.45, -5.96, 5.45, 11.0), "down"), ((-4.3, -5.65, 4.3, 8.0), "up")),                 # the sensor, the lens
)
TPS43_PADS = Footprint(                             # under the six pads on the trackpad's underside, by their printed names
    "tps43-pads",
    tuple(Pad(name, (x, 0), (1.5, 1.5), drill=(0.9, 0.9), round=True)
          for name, x in zip(("RDY", "RST", "GND", "3V3", "SCL", "SDA"), (-5.0, -3.0, -1.0, 1.0, 3.0, 5.0), strict=True)),
)
EC11 = Footprint(                                   # RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm, about its shaft
    "ec11-switch",
    (*(Pad(name, (x, y), (2.0, 2.0), drill=(1.0, 1.0), round=True) for name, x, y in (
        ("A", -7.5, 2.5), ("C", -7.5, 0.0), ("B", -7.5, -2.5), ("S1", 7.0, -2.5), ("S2", 7.0, 2.5))),
     *(Pad("", (0.0, y), (3.4, 2.0), drill=(3.0, 1.5), round=True) for y in (5.6, -5.6))),
    bodies=(((-6.2, -7.0, 6.2, 7.0), "up"),),
)
SCREEN_WIRES = Footprint(                           # four thin wires to the board of a screen
    "screen-wires", tuple(Pad(name, ((i - 1.5) * 2.54, 0.0), (1.7, 1.7), drill=(1.0, 1.0), round=True)
                          for i, name in enumerate(("GND", "VCC", "SCL", "SDA"))),
)
PTA1543 = Footprint(                                # Potentiometer_Bourns_PTA1543_Single_Slide, about its middle, pin 1 at the left end
    "pta1543",
    (*(Pad(name, at, (1.75, 1.75), drill=(1.2, 1.2), round=True) for name, at in (
        ("1", (-14.25, 1.75)), ("2", (-14.25, -1.75)), ("3", (14.25, 1.75)))),
     *(Pad("TAB", at, (2.7, 2.7), drill=(1.7, 1.7), round=True) for at in ((-10.1, -4.2), (-8.9, 4.2), (8.9, 4.2), (10.1, -4.2)))),
    bodies=(((-15.0, -4.5, 15.0, 4.5), "up"),),
)
MSOP_10_BELOW = Footprint(                          # MSOP-10_3x3mm_P0.5mm under the board, seen from above: pin 1 at the back on the right
    "msop-10-below",
    tuple(Pad(str(pin), (side * 2.1, y), (1.5, 0.35), "B")
          for side, pins in ((1, range(1, 6)), (-1, range(10, 5, -1))) for pin, y in zip(pins, (1.0, 0.5, 0.0, -0.5, -1.0), strict=True)),
    bodies=(((-1.5, -1.5, 1.5, 1.5), "down"),), clearance=0.15,
    marks=(("B", ((1.7, 1.75), (2.8, 1.75))),),                   # beside pin 1
)
SOIC_8_ABOVE = Footprint(                           # SOIC-8_3.9x4.9mm_P1.27mm
    "soic-8-above",
    tuple(Pad(str(pin), (side * 2.475, y), (1.95, 0.6), "F")
          for side, pins in ((-1, range(1, 5)), (1, range(8, 4, -1))) for pin, y in zip(pins, (1.905, 0.635, -0.635, -1.905), strict=True)),
    bodies=(((-2.0, -2.5, 2.0, 2.5), "up"),),
    marks=(("F", ((-3.3, 2.65), (-2.2, 2.65))),),                  # beside pin 1
)
TOGGLE = Footprint(                                 # Yuen Fung's drawing of its MT-0-102: lugs of 2.0 x 0.8 mm, about its lever
    "toggle-mts-102",
    tuple(Pad(name, (0.0, y), (3.3, 2.1), drill=(2.5, 1.2), round=True) for name, y in (("1", -4.7), ("2", 0.0), ("3", 4.7))),
    bodies=(((-4.0, -6.5, 4.0, 6.5), "up"),),
)
ADAPTER_WIRES = Footprint(                          # core/adapter.py
    "adapter-wires", tuple(Pad(name, ((i - 2.5) * 2.54, 0.0), (1.7, 1.7), drill=(1.0, 1.0), round=True)
                           for i, name in enumerate(("RAW", "GND", "INT", "3V3", "SCL", "SDA"))),
)
SOT_23_ABOVE = Footprint(                           # SOT-23_HandSoldering, pins 1 to 3
    "sot-23-above",
    tuple(Pad(name, at, (1.6, 0.8), "F") for name, at in (("1", (-1.2, 0.95)), ("2", (-1.2, -0.95)), ("3", (1.2, 0.0)))),
    bodies=(((-2.0, -1.5, 2.0, 1.5), "up"),),
)
SOT_23_5 = Footprint(                               # SOT-23-5_HandSoldering, pins 1 to 5
    "sot-23-5-both-faces",
    tuple(Pad(name, (side * x, y), (1.56, 0.65), face) for face, side in (("F", 1), ("B", -1))
          for name, x, y in (("1", -1.35, 0.95), ("2", -1.35, 0.0), ("3", -1.35, -0.95), ("4", 1.35, -0.95), ("5", 1.35, 0.95))),
    bodies=(((-2.2, -1.6, 2.2, 1.6), "down"),),
    marks=_marks(((2.45, 0.65), (2.45, 1.25))),                   # beside pin 1
)
JUMPER = Footprint(                                 # two pads a blob of solder joins, on either face
    "solder-jumper-both-faces",
    tuple(Pad(name, (x, 0), (1.0, 1.5), face, paste=False) for face in "FB" for name, x in (("1", -0.65), ("2", 0.65))),
    bodies=(((-1.3, -0.9, 1.3, 0.9), "up"),),
)

FOOTPRINTS: Mapping[str, Footprint] = {f.id: f for f in (
    MX_HOTSWAP, SK6812_MINI_E, DIODE, DIODE_BELOW, PRO_MICRO, USB4085, CHIP_0805, CHIP_1206, SURGE, FUSE_1812, JST_PH, SLIDE_SWITCH,
    BUTTON_6MM,
    PORT, PORT_MODULE, PORT_MODULE_ABOVE, CHIP_0805_BELOW, CHIP_0805_ABOVE, CHIP_0805_ABOVE_LINED, CHOC_HOTSWAP_BELOW,
    SCREEN_WIRES, SOIC_8_ABOVE, TOGGLE, PTA1543, MSOP_10_BELOW, ADAPTER_WIRES, TPS43_PADS, PMW3610, EC11, SOT_23_ABOVE, SOT_23_5, JUMPER)}

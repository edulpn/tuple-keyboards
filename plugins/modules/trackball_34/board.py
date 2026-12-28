"""The trackball's sensor board, which hangs under the cup in the half board's opening."""
from tuple_kb.core import parts
from tuple_kb.core.board import XY, Text, Wire
from tuple_kb.core.carrier import Carrier, OnBoard
from tuple_kb.core.signals import Signal as S

BALL_X = 2.9                        # mm from the bay's middle to the ball's, where the half board has its opening
FINE, TRACK, SUPPLY, SHORT = 0.2, 0.25, 0.4, 0.6        # mm; SHORT: PixArt asks for 0.5 between the charge pump and its capacitors

# Everything on the board is given from the ball's middle, which is the sensor's too. It is soldered in from below, with its data pins
# at the connector and its power pins at the capacitors. It has one line for data in both directions: that is MISO here, and MOSI
# reaches it through a resistor, so that the sensor can answer while the controller holds MOSI


def _on_board(footprint: str, x: float, y: float, nets: dict[str, str], part: parts.Part, turn: float = 0.0) -> OnBoard:
    return OnBoard(footprint, BALL_X + x, y, nets, part, turn)


def _chip(x: float, y: float, one: str, two: str, part: parts.Part, turn: float = 0.0, lined: bool = False) -> OnBoard:
    """`lined`: with a line towards the next one, which is so near that their pads look as if the parts lay across."""
    return _on_board("0805-above-lined" if lined else "0805-above", x, y, {"1": one, "2": two}, part, turn)


def _wire(net: str, width: float, *path: str | XY) -> Wire:
    return Wire(net, width, tuple(step if isinstance(step, str) else (BALL_X + step[0], step[1]) for step in path))


CARRIER = Carrier(
    outline=(BALL_X - 13.2, -12.7, BALL_X + 12.4, 13.75),
    corner=5.0,
    parts={
        "sensor": _on_board("pmw3610-below", 0.0, 0.0, {
            "+VCSEL": "+VCSEL", "SDIO": S.MISO, "SCLK": S.SCLK, "NCS": S.MODULE_CS, "VDDIO": "3V0", "NRESET": S.GPIO2, "MOTION": S.GPIO1,
            "VCP": "VCP", "PASS_T": "+VCSEL", "GND": "GND", "CP": "CP", "CN": "CN", "VDD": "1V8", "XYLASER": "-VCSEL",
            "-VCSEL": "-VCSEL"}, parts.PMW3610),
        "connector": _on_board("port-module-above", -8.9, 0.0, {
            "GND": "GND", "3V3": "3V3", "GPIO1": S.GPIO1, "GPIO2": S.GPIO2, "CS": S.MODULE_CS, "SCLK": S.SCLK, "MOSI": S.MOSI,
            "MISO": S.MISO}, parts.PORT_CONNECTOR, turn=-90),
        "resistor-mosi": _chip(2.4, 12.3, S.MOSI, S.MISO, parts.SHARED_LINE),
        # for the sensor's inputs and outputs only, some microamperes. Beside their pin the cable's wires leave it no room
        "capacitor-io": _chip(-2.6, 12.3, "3V0", "GND", parts.LED_CAPACITOR),
        "capacitor-laser": _chip(-3.6, -7.0, "+VCSEL", "GND", parts.CAPACITOR_10N),
        "capacitor-pump": _chip(6.8, 4.17, "CN", "CP", parts.LED_CAPACITOR, turn=90),
        "capacitor-pumped-small": _chip(7.0, 9.2, "GND", "VCP", parts.CAPACITOR_10N, turn=90, lined=True),
        "capacitor-pumped": _chip(8.9, 9.2, "GND", "VCP", parts.CAPACITOR_10U, turn=90),
        "capacitor-1v8-small": _chip(8.0, 1.0, "1V8", "GND", parts.LED_CAPACITOR, lined=True),
        "capacitor-1v8": _chip(8.0, -0.9, "1V8", "GND", parts.CAPACITOR_4U7),
        "regulator": _on_board("sot-23-above", 7.95, -4.2, {"1": "GND", "2": "1V8", "3": "3V3"}, parts.REGULATOR_1V8, turn=-90),
        "capacitor-3v3": _chip(3.6, -7.6, "GND", "3V3", parts.CAPACITOR_4U7),
        # the sensor takes 3.3 V at most for its inputs and outputs, and a controller may give a little more
        "regulator-io": _on_board("sot-23-above", 0.0, -9.7, {"1": "GND", "2": "3V0", "3": "3V3"}, parts.REGULATOR_3V0, turn=-90),
        "capacitor-3v0": _chip(-3.9, -11.05, "GND", "3V0", parts.CAPACITOR_4U7),
    },
    wires=(
        # from the connector's contacts to the sensor's pins beside them, and to MOSI's resistor behind the cutout
        _wire(S.MODULE_CS, FINE, "F", (-7.0, 4.25), (-5.66, 4.25), (-5.35, 3.94)),
        _wire(S.SCLK, FINE, "F", (-6.95, 5.25), (-6.5, 5.7), "B", (-6.2, 5.4), (-6.2, 1.23), (-5.35, 0.38)),
        _wire(S.MISO, FINE, "F", (-7.0, 4.75), (-8.3, 4.75), (-8.7, 4.35), "B", (-8.7, 2.15), (-5.45, -1.1), (-5.35, -1.1), (-5.35, -1.4)),
        _wire(S.GPIO2, FINE, "F", (-7.0, 3.75), (-9.35, 3.75), (-9.35, 5.0), (-8.6, 5.75), (-8.1, 5.75), (-7.4, 6.45), (-6.8, 6.45), "B",
              (-5.75, 7.5), (-5.35, 7.5)),
        _wire(S.MOSI, FINE, "F", (-7.0, 3.25), (-8.0, 3.25), (-8.1, 3.15), "B", (-8.1, 7.55), (-6.4, 9.25), (-6.4, 9.55), (-4.35, 11.6),
              (-0.1, 11.6), (0.0, 11.7), "F", (0.6, 12.3), (1.4, 12.3)),
        _wire(S.GPIO1, FINE, "F", (-7.0, 2.75), (-7.6, 2.75), (-8.0, 2.35), "B", (-7.4, 2.95), (-7.4, 6.7), (-5.35, 8.75), (-5.35, 9.28)),
        _wire("3V3", FINE, "F", (-7.0, 1.25), (-8.6, 1.25), (-8.8, 1.05), (-8.8, -1.05), (-8.6, -1.25), (-7.0, -1.25)),
        _wire("3V3", TRACK, "F", (-8.0, -1.25), (-8.0, -4.2), "B", (-4.85, -7.35), (-4.0, -7.35)),
        *(_wire("GND", FINE, "F", (-7.0, 0.75 * side), (-8.0, 0.75 * side), (-8.2, 0.55 * side), "B") for side in (-1, 1)),
        # round the right of the cutout, to the resistor and to the sensor's supply for its inputs and outputs
        _wire(S.MISO, FINE, "B", (-5.35, -1.4), (-6.05, -1.4), (-8.7, -4.05), (-8.7, -4.45), (-4.9, -8.25), (5.6, -8.25), (6.9, -6.95),
              (6.9, 9.85), (5.15, 11.6), (4.4, 11.6), "F", (3.7, 12.3), (3.4, 12.3)),
        _wire("3V0", TRACK, "F", (-0.95, -8.5), (-0.95, -8.1), (0.6, -6.55), (5.12, -6.55), (7.9, -3.77), "B", (7.6, -3.45), (7.6, 10.9),
              (5.55, 12.95), (-4.55, 12.95), (-4.7, 12.8), "F", (-4.2, 12.3), (-3.6, 12.3)),
        _wire("3V0", TRACK, "F", (-3.6, 12.3), (-4.15, 11.75), (-6.25, 9.65), (-6.25, 6.8), (-5.35, 5.9), (-5.35, 5.72)),
        # 3.3 V to both regulators, and the one's 3.0 V to its capacitor
        _wire("3V3", SUPPLY, "B", (-4.0, -7.35), (5.15, -7.35), (5.4, -7.6), "F", (4.6, -7.6)),
        _wire("3V3", SUPPLY, "F", (5.4, -7.6), (6.0, -7.6), (7.95, -5.65), (7.95, -5.4)),
        _wire("3V3", SUPPLY, "F", (4.6, -7.6), (4.6, -9.6), (3.3, -10.9), (0.0, -10.9)),
        _wire("3V0", SUPPLY, "F", (-0.95, -8.5), (-1.9, -9.1), (-1.9, -10.05), (-2.9, -11.05)),
        # the laser's supply, from the sensor's switch on the right round the front of its cutout
        _wire("+VCSEL", SUPPLY, "B", (5.35, 8.39), (6.35, 7.39), (6.35, -5.95), (5.65, -6.65), (-4.65, -6.65), (-5.35, -5.95),
              (-5.35, -3.18)),
        _wire("+VCSEL", SUPPLY, "F", (-5.35, -3.18), (-5.35, -6.25), (-4.6, -7.0)),
        _wire("-VCSEL", SUPPLY, "F", (5.35, -0.51), (5.35, -2.29)),
        # the charge pump and 1.8 V
        _wire("CN", SHORT, "F", (5.35, 3.05), (6.8, 3.17)),
        _wire("CP", SHORT, "F", (5.35, 4.83), (6.8, 5.17)),
        _wire("VCP", SHORT, "F", (5.35, 10.17), (7.0, 10.2), (8.9, 10.2)),
        _wire("1V8", SUPPLY, "F", (5.35, 1.27), (7.0, 1.0), (7.0, -3.0)),
        *(_wire("GND", TRACK, "F", at, "B") for at in ((-11.0, -3.0), (0.0, -9.6), (11.7, 1.2), (11.5, 8.0), (5.9, 11.7))),
        _wire("GND", FINE, "B", (-8.5, 13.22), (-9.0, 13.18), (-10.1, 12.83), (-11.1, 12.2)),       # outside the screw
        _wire("GND", TRACK, "F", (-1.6, 12.3), (-0.8, 12.3), (-0.7, 12.2), "B"),
        _wire("GND", SUPPLY, "F", (5.35, 6.61), (6.0, 6.61), (7.0, 7.61), (7.0, 8.2)),
    ),
    texts=(*(Text(value, (BALL_X + x, y), "F", turn=turn) for value, x, y, turn in (
        ("4k7", 5.42, 12.6, 0), ("100n", -6.9, 12.65, 0), ("10n", -3.6, -8.5, 0), ("4u7", 4.25, -9.14, 0), ("100n", 7.82, 6.54, 0),
        ("10n", 7.6, 11.6, 0), ("10u", 10.4, 9.0, 90), ("4u7", -6.45, -9.45, 0), ("3V0", 2.2, -10.2, 90), ("1V8", 10.6, -5.0, 90),
        ("100n", 10.4, 1.85, 90), ("4u7", 10.4, -1.7, 90))),
           Text("PIN 1", (BALL_X - 8.2, -2.9), "B")),                       # the sensor's first pin
    screws=tuple((BALL_X + x, y) for x, y in ((-8.9, 10.65), (-8.9, -10.65), (8.8, -9.8), (10.3, 4.9))),
)

"""The signals of a half board and the controller holes each one is on.

The map is the platform's, not a keyboard's: every half board uses it, whatever is fitted. A hole is named after
the Pro Micro pin there ("D4"). The rest are the extra pins: "B1" to "B5" along the bottom edge of an RP2040 board,
"M1" to "M3" in the middle of a nice!nano, both counted from the side D9 is on.
"""
from collections.abc import Container, Iterable, Mapping
from enum import StrEnum


class Signal(StrEnum):
    LINK_TX = "link-tx"
    LINK_RX = "link-rx"
    SDA = "sda"
    SCL = "scl"
    MISO = "miso"
    MOSI = "mosi"
    SCLK = "sclk"
    MODULE_CS = "module-cs"
    GPIO1 = "gpio1"
    GPIO2 = "gpio2"
    LED_DATA = "led-data"
    HAND = "hand"           # low on the rhs of a wired build
    ROW0 = "row0"
    ROW1 = "row1"
    ROW2 = "row2"
    ROW3 = "row3"
    ROW4 = "row4"
    COL0 = "col0"
    COL1 = "col1"
    COL2 = "col2"
    COL3 = "col3"
    COL4 = "col4"
    COL5 = "col5"


# signal: (the holes it is on, joined on the board; what the controller's pin must be able to do)
#   digital  any input or output that changes slower than 10 kHz
#   fast     an output that changes faster than that (the nRF52840 rates some pins for 10 kHz only)
#   analog   digital, and readable as a voltage: the module port promises it on both its GPIOs
#   bus.role one role on a hardware bus
SOCKET: Mapping[Signal, tuple[tuple[str, ...], str]] = {
    Signal.LINK_TX: (("D1",), "uart.tx"),
    Signal.LINK_RX: (("D0",), "uart.rx"),
    Signal.SDA: (("D2",), "i2c.sda"),
    Signal.SCL: (("D3",), "i2c.scl"),
    Signal.MISO: (("D4",), "spi.miso"),
    Signal.MODULE_CS: (("D5",), "digital"),
    Signal.SCLK: (("D6",), "spi.sclk"),
    Signal.MOSI: (("D7",), "spi.mosi"),
    Signal.LED_DATA: (("D8",), "fast"),
    Signal.GPIO1: (("D20",), "analog"),
    Signal.GPIO2: (("D19",), "analog"),
    Signal.ROW0: (("D21",), "digital"),
    Signal.ROW1: (("D18",), "digital"),
    Signal.ROW2: (("D15",), "digital"),
    Signal.ROW3: (("D16",), "digital"),
    Signal.ROW4: (("D10",), "digital"),
    Signal.COL0: (("D14",), "digital"),
    Signal.COL1: (("D9",), "digital"),
    Signal.COL2: (("B1", "M1"), "digital"),
    Signal.COL3: (("B2", "M2"), "digital"),
    Signal.COL4: (("B3", "M3"), "digital"),
    Signal.COL5: (("B4",), "digital"),
    Signal.HAND: (("B5",), "digital"),
}
class Jumper(StrEnum):
    """The solder jumpers of a half board, all open as delivered."""
    FIVE_VOLTS = "5V"           # the controller's RAW pin to the 5 V line
    COL5 = "COL5"               # the last column to the hole in JUMPERED
    RHS = "RHS"                 # HAND to ground
    LED_BYPASS = "LED bypass"   # LED data past the LEDs that aren't fitted, to the module port
    LED_LINK = "LED link"       # the module port's LED data from the link's TX pin, which a wireless build doesn't use


# a solder jumper joins the signal to this hole, for a controller with a pin in none of the signal's own. So on an nRF52840 board the last
# column takes the hole of the LED data, and a module's LED data the one of the link, which Bluetooth leaves free
JUMPERED: Mapping[Signal, str] = {Signal.COL5: "D8", Signal.LED_DATA: "D1"}

# buses, the LED data that runs through every LED in turn, and the rows, as a module's keys sit on columns of their own; anything else
# belongs to one plugin
SHARED = frozenset({Signal.SDA, Signal.SCL, Signal.MISO, Signal.MOSI, Signal.SCLK, Signal.LED_DATA, Signal.ROW0, Signal.ROW1, Signal.ROW2,
                    Signal.ROW3, Signal.ROW4})


def hole_for(signal: Signal, pins: Container[str]) -> str | None:
    """The hole where a controller with pins in these holes meets the signal."""
    holes = [hole for hole in SOCKET[signal][0] if hole in pins and not _taken(hole, pins)]
    return next((hole for hole in (*holes, JUMPERED.get(signal)) if hole in pins), None)


def _taken(hole: str, pins: Container[str]) -> bool:
    """Whether a jumper brings another signal to it, which has no pin of its own."""
    return any(to == hole and not any(own in pins for own in SOCKET[signal][0]) for signal, to in JUMPERED.items())


def can_carry(functions: Iterable[str], wanted: str) -> bool:
    """Whether a chip pin with these functions ("digital", "spi0.miso", ...) can do `wanted`."""
    return wanted in functions or any(_generic(f) == wanted for f in functions)


def bus_instances(functions: Iterable[str], wanted: str) -> frozenset[str]:
    """The hardware buses ("spi0") on which these functions offer `wanted` ("spi.miso")."""
    return frozenset(f.split(".")[0] for f in functions if "." in f and _generic(f) == wanted)


def _generic(function: str) -> str:
    bus, dot, role = function.partition(".")
    return bus.rstrip("0123456789") + dot + role if dot else function

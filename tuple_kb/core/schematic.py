"""What is joined to what on a half board: for every place, its pads and their nets.

This is the platform's circuit. Every keyboard has the same one, apart from which keys sit at which matrix positions, and
every build fits some of its parts. The controller's holes carry the signals of `signals.SOCKET`.
"""
from collections.abc import Mapping

from tuple_kb.core.keyboard import Key, Keyboard
from tuple_kb.core.signals import SOCKET, Jumper, Signal

GND, V33, V5, RAW = "GND", "3V3", "5V", "RAW"
MODULE_RAW = "MODULE-RAW"                # RAW behind the module port's fuse
MODULE_KEY = (4, 1)                     # row and column: the matrix position that every keyboard leaves to a module's key, such as a knob's
Nets = Mapping[str, str]

CONTROLLER: Nets = {"GND": GND, "VCC": V33, "RAW": RAW, "RST": "RST", "D8": Signal.LED_DATA,
                    **{hole: signal for signal, (holes, _) in SOCKET.items() for hole in holes}}

LINK: Mapping[str, Nets] = {
    "link-fuse": {"1": "LINK-5V", "2": V5},
    "link-jack": {"GND": GND, "5V": "LINK-5V", "D+": "LINK-D+", "D-": "LINK-D-"},   # the rhs meets them the other way
    "link-resistor-tx": {"1": "LINK-D+", "2": Signal.LINK_TX},                      # round, so TX meets RX
    "link-resistor-rx": {"1": "LINK-D-", "2": Signal.LINK_RX},
    "link-surge-tx": {"1": "LINK-D+", "2": GND},
    "link-surge-rx": {"1": "LINK-D-", "2": GND},
    "link-capacitor-tx": {"1": Signal.LINK_TX, "2": GND},
    "link-capacitor-rx": {"1": Signal.LINK_RX, "2": GND},
}
POWER: Mapping[str, Nets] = {
    "battery-socket": {"+": "BATTERY", "-": GND},
    "battery-switch": {"1": RAW, "2": "BATTERY"},
}
MODULE: Mapping[str, Nets] = {
    "module-fuse": {"1": RAW, "2": MODULE_RAW},
    "module-connector": {"3V3": V33, "GND": GND, "RAW": MODULE_RAW, "SDA": Signal.SDA, "SCL": Signal.SCL,
                         "MOSI": Signal.MOSI, "MISO": Signal.MISO, "SCLK": Signal.SCLK, "CS": Signal.MODULE_CS,
                         "GPIO1": Signal.GPIO1, "GPIO2": Signal.GPIO2, "LED": "LED-END", "COL1": Signal.COL1,
                         **{f"ROW{n}": Signal(f"row{n}") for n in range(5)}},
}
# the same as a module sees it: whatever fuse its supply and whatever LEDs the data have come through
MODULE_PORT: Nets = {**MODULE["module-connector"], "RAW": RAW, "LED": Signal.LED_DATA}
JUMPERS: Mapping[Jumper, Nets] = {
    Jumper.FIVE_VOLTS: {"1": RAW, "2": V5},
    Jumper.COL5: {"1": Signal.COL5, "2": Signal.LED_DATA},
    Jumper.RHS: {"1": Signal.HAND, "2": GND},
    Jumper.LED_BYPASS: {"1": Signal.LED_DATA, "2": "LED-END"},
    Jumper.LED_LINK: {"1": Signal.LINK_TX, "2": "LED-END"},
}
LED_BUFFER: Nets = {"2": Signal.LED_DATA, "3": GND, "4": "LED-BUFFERED", "5": V5}   # SN74LV1T34


def row_net(row: int) -> str:
    return Signal(f"row{row}")


def col_net(col: int) -> str:
    return Signal(f"col{col}")


def switch_net(row: int, col: int) -> str:
    """Between a switch and its diode."""
    return f"SW{row}{col}"


def led_net(before: int, count: int) -> str:
    """The LED data going into the LED with this number, counted from 0; `count` is what comes out of the last one."""
    return "LED-END" if before == count else f"LED-{before}"


def of_key(key: Key, led: int, leds: int) -> Mapping[str, Nets]:
    """A key's own parts. `led` is its number in the chain."""
    switch = switch_net(key.row, key.col)
    return {
        "key-switches": {"COL": col_net(key.col), "DIODE": switch},
        "key-diodes": {"A": switch, "K": row_net(key.row)},                         # current from column to row
        "key-leds": {"VDD": V5, "GND": GND, "DIN": led_net(led, leds), "DOUT": led_net(led + 1, leds)},
        "led-capacitors": {"1": V5, "2": GND},
    }


def of_board(keyboard: Keyboard) -> Mapping[str, Nets]:
    """Every part that isn't a key's, by place."""
    out = {"controller": CONTROLLER, "reset-button": {"1": "RST", "2": GND}, **LINK, **POWER, **MODULE,
           "led-buffer": LED_BUFFER, "led-buffer-capacitor": {"1": V5, "2": GND},
           "led-resistor": {"1": "LED-BUFFERED", "2": led_net(0, len(keyboard.keys))},
           **{jumper_place(jumper): nets for jumper, nets in JUMPERS.items()}}
    return out


def jumper_place(jumper: Jumper) -> str:
    return "jumper-" + jumper.lower().replace(" ", "-")

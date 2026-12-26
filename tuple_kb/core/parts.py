"""Components that go on a half board, each defined once.

Everything that needs to know something about a component reads it here. A field is added when the first
thing that uses it is built: footprints' pads with the half board, bodies with the case, ordering names
with the parts list.
"""
from dataclasses import dataclass

from tuple_kb.core import values


@dataclass(frozen=True)
class Part:
    id: str
    title: str
    footprint: str      # the copper it needs: two parts with the same footprint fit the same place
    height: float       # mm it stands off the board, with what plugs into it


def _resistor(ohms: float) -> Part:
    return Part(f"resistor-{ohms:.0f}", f"{ohms:.0f} Ω resistor, 0805", "0805-both-faces", 0.7)


def _capacitor(farads: float) -> Part:
    amount, unit = (farads * 1e9, "n") if farads >= 1e-9 else (farads * 1e12, "p")
    return Part(f"capacitor-{amount:.0f}{unit}", f"{amount:.0f} {unit}F ceramic capacitor, 0805", "0805-both-faces", 1.4)


# the Pro Micro's 24 holes, five on the bottom edge, and three in the middle twice: for the nice!nano and its clone
CONTROLLER_SOCKET = "pro-micro-extra-pins"
CONTROLLER_HEIGHT = 2.5 + 3.2           # a pin header, and a board with its USB port sunk into it

RP2040_CE = Part("rp2040-ce", "RP2040 Community Edition board with the bottom row", CONTROLLER_SOCKET, CONTROLLER_HEIGHT)
NICE_NANO = Part("nice-nano-v2", "nice!nano v2 or SuperMini nRF52840", CONTROLLER_SOCKET, CONTROLLER_HEIGHT)
DIODE = Part("1n4148w", "1N4148W diode, SOD-123", "sod-123-both-faces", 1.4)
MX_SOCKET = Part("mx-hotswap-socket", "MX hotswap socket", "mx-hotswap-both-faces", 2.4)
LED = Part("sk6812-mini-e", "SK6812 MINI-E LED", "sk6812-mini-e-both-faces", 1.9)
LED_BUFFER = Part("sn74lv1t34", "SN74LV1T34 buffer, SOT-23-5", "sot-23-5-both-faces", 1.5)
LED_RESISTOR = _resistor(values.LED_DATA_OHMS)
LED_CAPACITOR = _capacitor(values.LED_CAPACITOR)
USB_C_JACK = Part("usb-c-jack", "USB-C jack, through-hole (GCT USB4085)", "usb-c-gct-usb4085", 3.46)
LINK_RESISTOR = _resistor(values.LINK_OHMS)
LINK_CAPACITOR = _capacitor(values.LINK_CAPACITOR)
FUSE = Part("mf-msmf075", "resettable fuse, 0.75 A, 1812 (Bourns MF-MSMF075)", "fuse-1812-both-faces", 1.9)
BATTERY_SOCKET = Part("jst-ph-2", "JST PH 2-pin socket, through-hole", "jst-ph-2-both-ways", 10.5)   # + - +; wires out of its end
SLIDE_SWITCH = Part("slide-switch", "slide switch, 0.3 A, through-hole (C&K JS202011AQN)", "slide-switch", 3.5)
VIK_CONNECTOR = Part("vik-fpc-12", "VIK connector: 12-pin 0.5 mm FPC, contacts at the bottom (FPC05012-09200 or Hirose FH12-12S-0.5SH)",
                     "vik-both-faces", 2.0)
RESET_BUTTON = Part("button-6mm", "6 mm push button, through-hole", "button-6mm", 4.3)
BUTTON_HEADER = Part("header-2", "two wires, soldered into a 2-pin header's holes", "header-2", 2.0)

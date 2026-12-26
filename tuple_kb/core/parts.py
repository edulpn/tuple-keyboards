"""Components that go on a half board, each defined once.

Everything that needs to know something about a component reads it here. A field is added when the first
thing that uses it is built: footprints' pads with the half board, bodies with the case, ordering names
with the parts list.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Part:
    id: str
    title: str
    footprint: str      # the copper it needs: two parts with the same footprint fit the same place


# the Pro Micro's 24 holes, five on the bottom edge, and three in the middle twice: for the nice!nano and its clone
CONTROLLER_SOCKET = "pro-micro-extra-pins"

RP2040_CE = Part("rp2040-ce", "RP2040 Community Edition board with the bottom row", CONTROLLER_SOCKET)
NICE_NANO = Part("nice-nano-v2", "nice!nano v2 or SuperMini nRF52840", CONTROLLER_SOCKET)
DIODE = Part("1n4148w", "1N4148W diode, SOD-123", "sod-123-both-faces")
MX_SOCKET = Part("mx-hotswap-socket", "MX hotswap socket", "mx-hotswap-both-faces")
LED = Part("sk6812-mini-e", "SK6812 MINI-E LED", "sk6812-mini-e-both-faces")
LED_BUFFER = Part("sn74lv1t34", "SN74LV1T34 buffer, SOT-23-5", "sot-23-5-both-faces")
LED_RESISTOR = Part("resistor-330", "330 Ω resistor, 0805", "0805-both-faces")
LED_CAPACITOR = Part("capacitor-100n", "100 nF ceramic capacitor, 0805", "0805-both-faces")
USB_C_JACK = Part("usb-c-jack", "USB-C jack, through-hole (GCT USB4085)", "usb-c-gct-usb4085")
LINK_RESISTOR = Part("resistor-100", "100 Ω resistor, 0805", "0805-both-faces")
LINK_CAPACITOR = Part("capacitor-1n", "1 nF ceramic capacitor, 0805", "0805-both-faces")
FUSE = Part("mf-msmf075", "resettable fuse, 0.75 A, 1812 (Bourns MF-MSMF075)", "fuse-1812-both-faces")
BATTERY_SOCKET = Part("jst-ph-2", "JST PH 2-pin socket, through-hole", "jst-ph-2-both-ways")     # three holes, + - +
SLIDE_SWITCH = Part("slide-switch", "slide switch, through-hole (C&K OS102011MA1QN1)", "slide-switch")
VIK_CONNECTOR = Part("vik-fpc-12", "VIK connector: 12-pin 0.5 mm FPC", "vik-both-faces")
RESET_BUTTON = Part("button-6mm", "6 mm push button, through-hole", "button-6mm")
BUTTON_HEADER = Part("header-2", "2-pin header, through-hole", "header-2")

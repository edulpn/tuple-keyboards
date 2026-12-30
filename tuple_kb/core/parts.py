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
    maker: str = ""     # the maker's part number, which DigiKey and others go by
    lcsc: str = ""
    bought: bool = True
    value: float = 0.0  # ohm, farad, or the volts that a regulator gives


@dataclass(frozen=True)
class Item:
    """Something to buy that isn't soldered to a board."""
    what: str
    count: int = 1
    per: str = "half"   # or "key", or "keyboard"
    maker: str = ""
    lcsc: str = ""


def _resistor(ohms: float, maker: str, lcsc: str) -> Part:
    amount = f"{ohms / 1e3:g} kΩ" if ohms >= 1e3 else f"{ohms:.0f} Ω"
    return Part(f"resistor-{ohms:.0f}", f"{amount} resistor, 0805", "0805-both-faces", 0.7, maker, lcsc, value=ohms)


def _capacitor(farads: float, kind: str, maker: str, lcsc: str) -> Part:
    amount, unit = next((farads * by, unit) for by, unit in ((1e6, "µ"), (1e9, "n"), (1e12, "p")) if round(farads * by, 6) >= 1)
    return Part(f"capacitor-{amount:.3g}{unit}",
                f"{amount:.3g} {unit}F ceramic capacitor, {kind}, 0805", "0805-both-faces", 1.4, maker, lcsc, value=farads)


# the Pro Micro's 24 holes, five on the bottom edge, and three in the middle twice: for the nice!nano and its clone
CONTROLLER_SOCKET = "pro-micro-extra-pins"
CONTROLLER_HEIGHT = 2.5 + 3.2           # a pin header, and a board with its USB port sunk into it

RP2040_CE = Part("rp2040-ce", "RP2040 Community Edition board with the bottom row", CONTROLLER_SOCKET, CONTROLLER_HEIGHT)
NICE_NANO = Part("nice-nano-v2", "nice!nano v2 or SuperMini nRF52840", CONTROLLER_SOCKET, CONTROLLER_HEIGHT)
DIODE = Part("1n4148w", "1N4148W diode, SOD-123", "sod-123-both-faces", 1.4, "1N4148W", "C81598")
MX_SOCKET = Part("mx-hotswap-socket", "MX hotswap socket", "mx-hotswap-both-faces", 2.4, "CPG151101S11-16", "C41430893")
CHOC_SOCKET = Part("choc-hotswap-socket", "Kailh Choc hotswap socket", "choc-hotswap-below", 1.8, "CPG135001S30", "C5333465")
LED = Part("sk6812-mini-e", "SK6812 MINI-E LED", "sk6812-mini-e-both-faces", 1.9, "SK6812MINI-E", "C5149201")
LED_BUFFER = Part("sn74lv1t34", "SN74LV1T34 buffer, SOT-23-5", "sot-23-5-both-faces", 1.5, "SN74LV1T34DBVR", "C100024")
LED_RESISTOR = _resistor(values.LED_DATA_OHMS, "0805W8F3300T5E", "C17630")
LED_CAPACITOR = _capacitor(values.LED_CAPACITOR, "X7R", "CL21B104KBCNNNC", "C1711")
USB_C_JACK = Part("usb-c-jack", "USB-C jack, through-hole (GCT USB4085)", "usb-c-gct-usb4085", 3.46, "USB4085-GF-A", "C7095263")
LINK_RESISTOR = _resistor(values.LINK_OHMS, "0805W8F6800T5E", "C17798")
LINK_CAPACITOR = _capacitor(values.LINK_CAPACITOR, "C0G", "CC0805JRNPO9BN561", "C107119")
SHARED_LINE = _resistor(values.ONE_LINE_OHMS, "0805W8F4701T5E", "C17673")
STRAP = _resistor(values.STRAP_OHMS, "0805W8F1001T5E", "C17513")
PULL_UP = _resistor(4700, "0805W8F4701T5E", "C17673")
KNOB_PULL_UP = _resistor(220e3, "0805W8F2203T5E", "C17556")          # 15 uA through a closed contact, so a battery lasts
FUSE = Part("mf-msmf075", "resettable fuse, 0.75 A, 1812 (Bourns MF-MSMF075)", "fuse-1812-both-faces", 1.9, "MF-MSMF075-2", "C84140")
LINK_SURGE = Part("pesd5v0u1ba", "surge protection diode for 5 V, either way round, SOD-323 (Nexperia PESD5V0U1BA)",
                  "sod-323-both-faces", 1.1, "PESD5V0U1BA,115", "C552574")
PORT_FUSE = Part("smd1206p050tf", "resettable fuse, 0.4 A, 6 V, 1206 (Ruilon SMD1206P050TF)", "1206-both-faces", 1.0,
                 "SMD1206P050TF", "C20799")
BATTERY_SOCKET = Part("jst-ph-2", "JST PH 2-pin socket, through-hole", "jst-ph-2-both-ways", 10.5,
                      "B2B-PH-K-S", "C131337")           # three holes, + - +; the plug's wires come out of its end
SLIDE_SWITCH = Part("slide-switch", "slide switch, 0.3 A, through-hole (C&K JS202011AQN)", "slide-switch", 3.5,
                    "JS202011AQN", "C221662")
PORT_CONNECTOR = Part("port-fpc-22", "module port: 22-pin 0.5 mm FPC connector, contacts at the bottom (JUSHUO AFC01-S22FCA-00 or Hirose "
                      "FH12-22S-0.5SH)", "port-both-faces", 2.0, "AFC01-S22FCA-00", "C262668")
FOR_A_MODULE = {"module-connector": PORT_CONNECTOR, "module-fuse": PORT_FUSE}     # what it needs on the half board
RESET_BUTTON = Part("button-6mm", "6 mm push button, through-hole", "button-6mm", 4.3, "TS-1002-04326", "C455089")
ENCODER = Part("ec11e", "rotary encoder with a push button (Alps EC11E)", "ec11-switch", 6.5, "EC11E15244G1", "C370970")
OLED_091 = Part("oled-0.91", "0.91 inch OLED screen on its small board, 128 x 32, SSD1306, I2C, four holes at one end, 39 × 13 mm at most",
                "screen-wires", 0.0, "HS91L02W2C01", "C5248081")
SLIDER = Part("pta1543", "slider, 15 mm, 100 kΩ linear, 15 mm lever (Bourns PTA1543)", "pta1543", 6.5, "PTA1543-2015CPB104")
ADS1115 = Part("ads1115", "16-bit ADC with four inputs, VSSOP-10 (TI ADS1115)", "msop-10-below", 1.1, "ADS1115IDGSR", "C37593")
AS5600 = Part("as5600", "magnetic angle sensor, SO-8 (ams AS5600)", "soic-8-above", 1.75, "AS5600-ASOM", "C499458")
TOGGLE = Part("mts-102", "toggle switch, on-on, M6 thread, straight pins 4.7 mm apart (Yuen Fung MT-0-102-A101-M200-RS, MTS-102 type)",
              "toggle-mts-102", 9.5, "MT-0-102-A101-M200-RS", "C1788492")
WIRES = Part("adapter-wires", "six holes for thin wires", "adapter-wires", 0.0, bought=False)
TPS43 = Part("tps43", "trackpad, Azoteq TPS43", "tps43-pads", 2.0, "TPS43-201A-S", "C7073363")
PMW3610 = Part("pmw3610", "laser motion sensor, PixArt PMW3610DM-SUDU", "pmw3610-below", 1.7, "PMW3610DM-SUDU", "C42442560")
REGULATOR_1V8 = Part("xc6206-1v8", "1.8 V regulator, SOT-23 (Torex XC6206P182MR)", "sot-23-above", 1.3, "XC6206P182MR", "C21659", value=1.8)
REGULATOR_3V0 = Part("xc6206-3v0", "3.0 V regulator, SOT-23 (Torex XC6206P302MR)", "sot-23-above", 1.3, "XC6206P302MR-G", "C9972",
                     value=values.SENSOR_IO_VOLTS)
CAPACITOR_10N = _capacitor(10e-9, "X7R", "CL21B103KBANNNC", "C1710")
CAPACITOR_4U7 = _capacitor(4.7e-6, "X5R", "CL21A475KAQNNNE", "C1779")
CAPACITOR_10U = _capacitor(10e-6, "X7R", "CL21B106KOQNNNE", "C95841")
MODULE_CABLE = Item("flat cable, 22 contacts, 0.5 mm apart, on the same side at both ends (type A), 50 mm", lcsc="C2857506")
M2_INSERT = Item("M2 heat-set insert, 3.6 mm wide, 3 mm long")       # for a 3.2 mm hole

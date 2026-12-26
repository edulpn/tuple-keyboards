from tuple_kb.core import parts
from tuple_kb.core.firmware import Zmk
from tuple_kb.core.plugin import ChipPin, Kind, Needs, Plugin, Provides

# hole: chip pin, from the nice!nano v2's pinout
PINS = {"D1": "P0.06", "D0": "P0.08", "D2": "P0.17", "D3": "P0.20", "D4": "P0.22", "D5": "P0.24", "D6": "P1.00",
        "D7": "P0.11", "D8": "P1.04", "D9": "P1.06", "D21": "P0.31", "D20": "P0.29", "D19": "P0.02", "D18": "P1.15",
        "D15": "P1.13", "D14": "P1.11", "D16": "P0.10", "D10": "P0.09",
        "M1": "P1.01", "M2": "P1.02", "M3": "P1.07"}
# the nRF52840 can put any bus on any pin, but these are rated for signals up to 10 kHz ("low frequency I/O only")
SLOW = {"P1.04", "P1.06", "P0.31", "P0.29", "P0.02", "P1.15", "P1.13", "P1.11", "P0.10", "P0.09",
        "P1.01", "P1.02", "P1.07"}
ANALOG = {"P0.31", "P0.29", "P0.02"}
BUSES = {"spi0.miso", "spi0.mosi", "spi0.sclk", "i2c0.sda", "i2c0.scl", "uart0.tx", "uart0.rx"}


def functions(pin: str) -> frozenset[str]:
    return frozenset({"digital"} | (set() if pin in SLOW else {"fast"} | BUSES) | ({"analog"} if pin in ANALOG else set()))


PLUGIN = Plugin(
    id="nice-nano",
    kind=Kind.CONTROLLER,
    title="nice!nano v2, or its clone SuperMini nRF52840",
    firmware={"zmk": Zmk(both="""
/* D16 and D10 are the chip's NFC pins, and here two of the matrix's rows */
&uicr {
    nfct-pins-as-gpios;
};
""")},
    needs=Needs(current_ma={"3V3": 20.0}),          # an allowance, radio on
    provides=Provides(
        pins={hole: ChipPin(pin, functions(pin)) for hole, pin in PINS.items()},
        # the platform's own limits: together, what the battery's switch is rated for with some to spare. No 5V: RAW is the battery
        rails_ma={"3V3": 200.0, "RAW": 50.0},
        usb_ma=500.0,
        charge_ma=100.0,                            # as delivered, without its boost jumper
        features=frozenset({"ble", "charger"}),
    ),
    parts={"controller": parts.NICE_NANO, "reset-button": parts.RESET_BUTTON},
    items=(parts.Item("pin header, 1 × 40, 2.54 mm, its plastic 2.5 mm high", maker="2.54-1*40P", lcsc="C2337"),),
)

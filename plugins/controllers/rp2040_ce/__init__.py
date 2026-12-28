from tuple_kb.core import parts
from tuple_kb.core.firmware import Qmk
from tuple_kb.core.plugin import ChipPin, Kind, Needs, Plugin, Provides

# hole: GPIO, the RP2040 Community Edition pinout with its bottom row
GPIO = {"D1": 0, "D0": 1, "D2": 2, "D3": 3, "D4": 4, "D5": 5, "D6": 6, "D7": 7, "D8": 8, "D9": 9, "D21": 29,
        "D20": 28, "D19": 27, "D18": 26, "D15": 22, "D14": 20, "D16": 23, "D10": 21,
        "B1": 12, "B2": 13, "B3": 14, "B4": 15, "B5": 16}


def functions(gpio: int) -> frozenset[str]:
    """What a GPIO can do, from the RP2040 datasheet's function table. The table repeats every 4 GPIOs for the
    roles and every 8 (SPI, UART) or 4 (I2C) for the bus numbers."""
    spi, uart, i2c = gpio // 8 % 2, (gpio + 4) // 8 % 2, gpio // 2 % 2
    out = {"digital", "fast", f"i2c{i2c}.{('sda', 'scl')[gpio % 2]}"}
    out.add(f"spi{spi}.{('miso', 'cs', 'sclk', 'mosi')[gpio % 4]}")
    if gpio % 4 < 2:
        out.add(f"uart{uart}.{('tx', 'rx')[gpio % 4]}")
    if gpio >= 26:
        out.add("analog")
    return frozenset(out)


PLUGIN = Plugin(
    id="rp2040-ce",
    kind=Kind.CONTROLLER,
    title="RP2040 Community Edition board with the bottom row",
    firmware={"qmk": Qmk(
        {"development_board": "promicro_rp2040"},       # I2C, and two presses of the reset button start the bootloader
        defines={"PICO_XOSC_STARTUP_DELAY_MULTIPLIER": "64"},       # the crystals of some cheap boards start slowly when cold
        rules={"SERIAL_DRIVER": "vendor"},
    )},
    needs=Needs(current_ma={"3V3": 30.0}),          # an allowance, both cores busy
    provides=Provides(
        pins={hole: ChipPin(f"GP{gpio}", functions(gpio)) for hole, gpio in GPIO.items()},
        rails_ma={"3V3": 200.0, "5V": 500.0},       # 3V3: the platform's own limit, below the board's regulator
        usb_ma=500.0,
    ),
    parts={"controller": parts.RP2040_CE, "reset-button": parts.RESET_BUTTON},
    items=(parts.Item("pin header, 1 × 40, 2.54 mm, its plastic 2.5 mm high", maker="2.54-1*40P", lcsc="C2337"),),
)

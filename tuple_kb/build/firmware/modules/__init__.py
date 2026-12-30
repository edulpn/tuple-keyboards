"""The code that runs the modules, in C and the same for both firmwares, and the list of all modules that it finds the one in its bay in.

`core` finds out what is there, knows the sensors, and turns what they say into movement, scrolling and clicks. `qmk` and `zmk` fit it into
each firmware."""
from pathlib import Path

from tuple_kb.build.firmware import common
from tuple_kb.core import straps
from tuple_kb.core.firmware import Pointer
from tuple_kb.core.plugin import Plugin
from tuple_kb.core.resolver import Design
from tuple_kb.core.signals import SOCKET, Signal

CODE = Path(__file__).parent
SENSORS = ("pmw3610", "iqs5xx", "as5600", "own")      # in the order of core/sensors.h
ON_SPI = ("pmw3610",)                           # whose lines are those of the resistors
ASKED = SENSORS[:2]                             # those that are asked in turn, without resistors
ADDRESSES = {"iqs5xx": 0x74, "as5600": 0x36, "own": 0x54}         # of the sensors on I2C and the other chips, as their drivers have them
SLIDERS_AT, SCREEN_AT = 0x48, 0x3C
TUNINGS = 2 * len(SENSORS)                      # 16 bits each: core/tuning.h
LINES = (Signal.GPIO1, Signal.GPIO2, Signal.SCLK, Signal.MOSI, Signal.MISO, Signal.MODULE_CS)      # in the order of core/port.h


def port_pin(design: Design, signal: Signal) -> str:
    """The controller's pin for one of the module port's lines, whether this build's modules use it or not."""
    (hole,) = SOCKET[signal][0]
    return design.controller.provides.pins[hole].name


def sources(design: Design, note: str) -> dict[str, str]:
    files = [file for folder in ("core", design.firmware) for file in sorted((CODE / folder).glob("*.[ch]"))]
    return {"modules/modules.c": _all(design, note)} | {f"modules/{file.relative_to(CODE)}": file.read_text() for file in files}


def pointers(design: Design) -> dict[str, Pointer]:
    """By sensor: that is how the firmware tells them apart."""
    out = {}
    for module in design.modules:
        if module.pointer and out.setdefault(module.pointer.sensor, module.pointer) != module.pointer:
            raise ValueError(f"two modules with a {module.pointer.sensor} that don't behave alike: the firmware can't tell which it is")
    return out


def strapped(design: Design) -> dict[tuple[str, str, int], Plugin]:
    """The modules that say what they are with resistors, by what those hold MISO and CS at, and by the address that is asked too."""
    out = {}
    for module in design.modules:
        held = straps.of(module)
        others = [name for name in ("encoder", "keys", "screen", "sliders", "chip_keys") if getattr(module, name)]
        if held == (straps.OPEN, straps.OPEN):
            if not module.pointer or module.pointer.sensor not in ASKED:
                raise ValueError(f"{module.id} has no sensor that could be asked and no resistor that says what it is")
            if others:
                raise ValueError(f"{module.id} has a sensor and {' and '.join(others)}: that takes resistors that say what it is")
            continue
        if module.pointer and module.pointer.sensor in ON_SPI:
            raise ValueError(f"{module.id} has a sensor and a resistor on the same line: it could never speak")
        if module.chip_keys and not (module.pointer and module.pointer.sensor == "own"):
            raise ValueError(f"{module.id} has keys on a chip, and only a controller of its own can tell of them")
        address = _address(module) if held == straps.ASKED else 0
        if (*held, address) in out:
            raise ValueError(f"{out[*held, address].id} and {module.id} say that they are the same: MISO {held[0]}, CS {held[1]}"
                             + (f", at 0x{address:02X}" if address else ""))
        out[*held, address] = module
    return out


def _address(module: Plugin) -> int:
    if len(module.needs.i2c) != 1:
        raise ValueError(f"{module.id} is told by its address on I2C, and has {len(module.needs.i2c)}")
    (address,) = module.needs.i2c
    answers = ADDRESSES[module.pointer.sensor] if module.pointer else SLIDERS_AT if module.sliders else SCREEN_AT
    if address != answers:
        raise ValueError(f"{module.id} says 0x{address:02X}, and the driver for what it has asks at 0x{answers:02X}")
    return address


def _all(design: Design, note: str) -> str:
    layers = design.keyboard.layers
    names = ", ".join(f'"{layer.name}"' for layer in layers)
    pointers_ = "\n".join(_pointer(design, one) for one in pointers(design).values())
    modules_ = "\n".join(_module(design, held, one) for held, one in strapped(design).items())
    return f'''// {note}
#include "core/bay.h"
#include "core/screen.h"
#include "core/sensors.h"

const pointing_t pointing[SENSORS] = {{
{pointers_}
}};

const module_t modules[] = {{
{modules_}
}};

const uint8_t module_count = sizeof(modules) / sizeof(modules[0]);
const bool on_battery = {_on_battery(design)};

const char *const screen_title = "{design.keyboard.title}", *const screen_layers[] = {{{names}}};
const uint8_t screen_layer_count = {len(layers)};
'''


def _on_battery(design: Design) -> str:
    return str("battery" in common.features(design, "lhs")).lower()


def _pointer(design: Design, pointer: Pointer) -> str:
    known = [layer.name for layer in design.keyboard.layers]

    def bits(layers: tuple[str, ...]) -> str:
        return " | ".join(f"1 << {known.index(name)}" for name in layers) or "0"
    values = {
        "turn": pointer.turn // 90, "cpi": pointer.cpi, "speed": pointer.speed, "scroll_step": pointer.scroll_step,
        "scroll_layers": bits(pointer.scroll_layers), "slow_layers": bits(pointer.slow_layers), "typing_ms": pointer.typing_ms,
        "taps": str(pointer.taps).lower(), "on_battery": _on_battery(design),
    }
    return f"    [{pointer.sensor.upper()}] = {{\n" + "".join(f"        .{name} = {value},\n" for name, value in values.items()) + "    },"


def _module(design: Design, held: tuple[str, str, int], module: Plugin) -> str:
    miso, cs, address = held
    values = {"miso": f"STRAP_{miso.upper()}", "cs": f"STRAP_{cs.upper()}"}
    if address:
        values["address"] = f"0x{address:02X}"
    if knob := module.encoder:
        values["knob"] = 4 * knob.pulses // knob.detents
        if values["knob"] not in (2, 4):
            raise ValueError(f"{module.id}: core/knob.c can't tell where the clicks are with {values['knob']} changes for each")
    if count := common.key_count(module):
        values["first_key"] = common.keys_on_modules(design).index(module.id)
        values["keys"] = count
    if module.keys:
        values["key_lines"] = f"{{{', '.join(f'LINE_{key.line.name}' for key in common.keys_of(module))}}}"
    if len({key.pulled for key in module.keys}) > 1:
        raise ValueError(f"{module.id}: some of its keys have resistors that hold their lines high, and some don't")
    if any(key.pulled for key in module.keys):
        values["own_pulls"] = "true"
    if module.screen:
        values["screen"] = module.screen.height
    if module.dims_leds:
        values["dims_leds"] = "true"
    if module.sliders:
        values["sliders"] = module.sliders
    if module.pointer:
        values["sensor"] = module.pointer.sensor.upper()
    return f"    {{{', '.join(f'.{name} = {value}' for name, value in values.items())}}},     // {module.id}"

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
SENSORS = ("pmw3610", "iqs5xx")                 # in the order of core/sensors.h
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


def strapped(design: Design) -> dict[tuple[str, str], Plugin]:
    """The modules that say what they are with resistors, by what those hold MISO and CS at."""
    out = {}
    for module in design.modules:
        held = straps.of(module)
        others = [name for name in ("encoder", "keys", "screen") if getattr(module, name)]
        if module.pointer and (others or held != (straps.OPEN, straps.OPEN)):
            raise ValueError(f"{module.id} has a sensor and {' and '.join(others) or 'a resistor that says what it is'}: "
                             "core/bay.c starts one or the other")
        if held == (straps.OPEN, straps.OPEN):
            if not module.pointer:
                raise ValueError(f"{module.id} has no sensor that could be asked and no resistor that says what it is")
        elif held in out:
            raise ValueError(f"{out[held].id} and {module.id} say that they are the same: MISO {held[0]}, CS {held[1]}")
        else:
            out[held] = module
    return out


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

const char *const screen_title = "{design.keyboard.title}", *const screen_layers[] = {{{names}}};
const uint8_t screen_layer_count = {len(layers)};
'''


def _pointer(design: Design, pointer: Pointer) -> str:
    known = [layer.name for layer in design.keyboard.layers]

    def bits(layers: tuple[str, ...]) -> str:
        return " | ".join(f"1 << {known.index(name)}" for name in layers) or "0"
    values = {
        "turn": pointer.turn // 90, "cpi": pointer.cpi, "speed": pointer.speed, "scroll_step": pointer.scroll_step,
        "scroll_layers": bits(pointer.scroll_layers), "slow_layers": bits(pointer.slow_layers), "typing_ms": pointer.typing_ms,
        "taps": str(pointer.taps).lower(), "on_battery": str("battery" in common.features(design, "lhs")).lower(),
    }
    return f"    [{pointer.sensor.upper()}] = {{\n" + "".join(f"        .{name} = {value},\n" for name, value in values.items()) + "    },"


def _module(design: Design, held: tuple[str, str], module: Plugin) -> str:
    miso, cs = held
    values = {"miso": f"STRAP_{miso.upper()}", "cs": f"STRAP_{cs.upper()}"}
    if knob := module.encoder:
        values["knob"] = 4 * knob.pulses // knob.detents
        if values["knob"] not in (2, 4):
            raise ValueError(f"{module.id}: core/knob.c can't tell where the clicks are with {values['knob']} changes for each")
    if module.keys:
        values["first_key"] = next(i for i, (one, _) in enumerate(common.keys_on_modules(design)) if one.id == module.id)
        values["keys"] = len(module.keys)
        values["key_lines"] = f"{{{', '.join(f'LINE_{key.line.name}' for key in common.keys_of(module))}}}"
    if module.screen:
        values["screen"] = module.screen.height
    return f"    {{{', '.join(f'.{name} = {value}' for name, value in values.items())}}},     // {module.id}"

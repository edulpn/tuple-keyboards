"""The code that runs the pointing modules, in C and the same for both firmwares, and the settings that a design gives it.

`core` knows the sensors and turns what they say into movement, scrolling and clicks. `qmk` and `zmk` fit it into each firmware."""
from pathlib import Path

from tuple_kb.build.firmware import common
from tuple_kb.core.firmware import Pointer
from tuple_kb.core.resolver import Design
from tuple_kb.core.signals import SOCKET, Signal

CODE = Path(__file__).parent
LINES = (Signal.GPIO1, Signal.GPIO2, Signal.SCLK, Signal.MOSI, Signal.MISO, Signal.MODULE_CS)      # in the order of core/port.h
FIELDS = ("sensor", "turn", "cpi", "speed", "scroll_step", "scroll_layers", "slow_layers", "typing_ms", "taps", "on_battery")


def pointers(design: Design) -> dict[str, Pointer]:
    """By the half they are on."""
    return {side: module.pointer for side, half in design.halves.items() for module in half.modules.values() if module.pointer}


def port_pin(design: Design, signal: Signal) -> str:
    """The controller's pin for one of the module port's lines, whether this build's modules use it or not."""
    (hole,) = SOCKET[signal][0]
    return design.controller.provides.pins[hole].name


def sources(design: Design, note: str) -> dict[str, str]:
    """Nothing for a keyboard without a pointing module."""
    if not pointers(design):
        return {}
    files = [file for folder in ("core", design.firmware) for file in sorted((CODE / folder).glob("*.[ch]"))]
    return {"pointing/settings.c": _settings(design, note)} | {f"pointing/{file.relative_to(CODE)}": file.read_text() for file in files}


def _settings(design: Design, note: str) -> str:
    known, found = [layer.name for layer in design.keyboard.layers], pointers(design)

    def bits(layers: tuple[str, ...]) -> str:
        return " | ".join(f"1 << {known.index(name)}" for name in layers) or "0"
    out = f'// {note}\n#include "core/settings.h"\n'
    for side, pointer in found.items():
        values = {
            "sensor": f"SENSOR_{pointer.sensor.upper()}",
            "turn": str((pointer.turn // 90 + (2 if side == "rhs" else 0)) % 4),        # a module goes in turned by half a turn there
            "cpi": str(pointer.cpi), "speed": str(pointer.speed), "scroll_step": str(pointer.scroll_step),
            "scroll_layers": bits(pointer.scroll_layers), "slow_layers": bits(pointer.slow_layers),
            "typing_ms": str(pointer.typing_ms), "taps": str(pointer.taps).lower(),
            "on_battery": str("battery" in common.features(design, side)).lower(),
        }
        out += f"\nstatic const pointing_t {side} = {{\n" + "".join(f"    .{name} = {values[name]},\n" for name in FIELDS) + "};\n"
    each = ", ".join(f"&{side}" if side in found else "NULL" for side in design.halves)
    return out + f"\nconst pointing_t *const pointing[2] = {{{each}}};\n"

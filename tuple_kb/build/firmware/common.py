"""What both firmwares need to know: every key's place and matrix position, the keymap in that order, and pins in text."""
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import groupby
from string import Template

from tuple_kb.build.firmware import keycodes
from tuple_kb.core.firmware import Encoder, Layer, ModuleKey, Screen
from tuple_kb.core.plugin import Kind, Plugin
from tuple_kb.core.resolver import Design, Half
from tuple_kb.core.signals import Signal

SIDES = ("lhs", "rhs")
TAP_MS = 400                                    # how long Enter, which scrolls while it is held, is still a tap
GAP = 2.0                                       # key pitches between the halves, in pictures of the layout


@dataclass(frozen=True)
class Position:
    """A key as the computer's side sees it: both halves beside each other, x to the right and y towards you, in key pitches."""
    side: str
    row: int                                    # on its own half
    col: int
    x: float                                    # its middle
    y: float
    w: float = 1.0
    h: float = 1.0
    turn: float = 0.0                           # degrees, clockwise


def positions(design: Design) -> list[Position]:
    """In reading order: a row of the lhs, the same row of the rhs. Last come the keys on modules, as `keys_on_modules` has them."""
    keyboard = design.keyboard
    rows = [list(row) for _, row in groupby(sorted(keyboard.keys, key=lambda k: (k.row, k.x)), key=lambda k: k.row)]
    wide = max(key.x for key in keyboard.keys) + GAP / 2 + 0.5
    halves = {"lhs": lambda x: x - wide, "rhs": lambda x: wide - x}
    found = [Position(side, k.row, k.col, place(k.x), -k.y, k.w, k.h, -k.rot if side == "lhs" else k.rot)
             for row in rows for side, place in halves.items() for k in (row if side == "lhs" else reversed(row))]
    for side, _, key, (x, y) in keys_on_modules(design):
        x, y = halves[side](x / design.pitch[0]), -y / design.pitch[1]
        found.append(Position(side, int(key.row[-1]), _column(design, side, key.col), x, y))
    left, top = min(p.x - p.w / 2 for p in found), min(p.y - p.h / 2 for p in found)
    return [Position(p.side, p.row, p.col, p.x - left, p.y - top, p.w, p.h, p.turn) for p in found]


def keys_on_modules(design: Design) -> list[tuple[str, Plugin, ModuleKey, tuple[float, float]]]:
    """Side, module, key, and its place on the half board in mm: each module's in reading order, a knob last. On the rhs a module goes in
    turned by half a turn, and that half is seen from its other face."""
    out = []
    for side, half in design.halves.items():
        for bay, module in half.modules.items():
            box, turn = design.keyboard.bays[bay].box, 1 if side == "lhs" else -1
            keys = sorted(module.keys, key=lambda k, turn=turn: (k.knob, -turn * round(k.y, 1), turn * k.x))
            out += [(side, module, key, ((box.x0 + box.x1) / 2 + key.x, (box.y0 + box.y1) / 2 + turn * key.y)) for key in keys]
    return out


def added_columns(design: Design, side: str) -> list[Signal]:
    """The lines that a half's modules use as columns, after the matrix's own."""
    return sorted({key.col for module in design.halves[side].modules.values() for key in module.keys if not key.col.startswith("col")},
                  key=list(Signal).index)


def columns(design: Design) -> int:
    """Of one half, as the firmware counts them: as many on both."""
    return design.matrix[1] + max(len(added_columns(design, side)) for side in SIDES)


def _column(design: Design, side: str, line: Signal) -> int:
    return int(line[-1]) if line.startswith("col") else design.matrix[1] + added_columns(design, side).index(line)


def names(design: Design, layer: Layer) -> list[str]:
    """The layer's keys, in the order of `positions`."""
    keys = layer.keys.split()
    if len(keys) != 2 * len(design.keyboard.keys):
        raise ValueError(f"layer '{layer.name}' has {len(keys)} keys, the keyboard {2 * len(design.keyboard.keys)}")
    for half in design.halves.values():
        for module in half.modules.values():
            keys += _on_module(module, layer)
    useless = {other.name for other in design.keyboard.layers if other.for_pointer} if keycodes.POINTER in lacks(design) else ()
    return [name.partition(keycodes.HELD)[0] if name.partition(keycodes.HELD)[2] in useless else name for name in keys]


def _on_module(module: Plugin, layer: Layer) -> list[str]:
    does = iter(layer.modules.get(module.id, module.keymap.get(layer.name, "")).split())
    count = sum(not key.knob for key in module.keys)
    names = list(does) or [keycodes.BELOW] * count
    if len(names) != count:
        raise ValueError(f"layer '{layer.name}' has {len(names)} keys for {module.id}, which has {count}")
    return names + [layer.knob[2] for key in module.keys if key.knob]


def lines(design: Design, codes: list[str], indent: str, separator: str) -> str:
    """The keymap as text, one line per row, its columns below each other."""
    places = positions(design)
    wide = max(map(len, codes)) + len(separator) + 1
    out = []
    for _, row in groupby(range(len(codes)), key=lambda i: (places[i].row, i >= 2 * len(design.keyboard.keys))):
        cells = [codes[i] + (separator if i < len(codes) - 1 else "") for i in row]
        out.append(indent + "".join(cell.ljust(wide) for cell in cells).rstrip())
    return "\n".join(out)


def encoders(design: Design) -> dict[str, Encoder]:
    """Each half's knob. The rhs's goes in turned by half a turn, which doesn't change which way is clockwise."""
    return {side: plugin.encoder for side, half in design.halves.items() for plugin in half.plugins if plugin.encoder}


def turns(design: Design, layer: Layer, side: str) -> tuple[str, str]:
    """What that half's knob does in the layer, turned left and turned right. Without one it does nothing."""
    return layer.knob[:2] if side in encoders(design) else ("___", "___")


def filled(value, words: Mapping[str, str]):
    """Text, or data with text in it, with every `$signal` replaced by its pin."""
    if isinstance(value, str):
        try:
            return Template(value).substitute(words)
        except KeyError as missing:
            raise ValueError(f"a plugin's firmware needs ${missing.args[0]}, which this keyboard doesn't have") from None
    if isinstance(value, Mapping):
        return {filled(key, words): filled(item, words) for key, item in value.items()}
    return value


def screens(design: Design) -> dict[str, Screen]:
    """By side."""
    return {side: plugin.screen for side, half in design.halves.items() for plugin in half.plugins if plugin.screen}


def words(half: Half, pin) -> dict[str, str]:
    """What the `$` words in a plugin's fragments stand for (`core/firmware.py`)."""
    return {signal.value.replace("-", "_"): pin(use.chip) for signal, use in half.pins.items()}


def lacks(design: Design) -> tuple[str, ...]:
    """The beginnings of the names of keys that do nothing on this keyboard."""
    fitted = [plugin for half in design.halves.values() for plugin in half.plugins]
    has = {keycodes.LIGHT: any(plugin.kind is Kind.LIGHTING for plugin in fitted),
           keycodes.POINTER: any(plugin.pointer for plugin in fitted)}
    return tuple(name for name, there in has.items() if not there)


def features(design: Design, side: str) -> frozenset[str]:
    """What the plugins of a half provide for others, such as a battery."""
    return frozenset().union(*(plugin.provides.features for plugin in design.halves[side].plugins))


def rows_of(design: Design, side: str, pin) -> list[str]:
    """The matrix's rows, in order."""
    return [pin(use.chip) for signal, use in sorted(design.halves[side].pins.items()) if signal.startswith("row")]


def columns_of(design: Design, side: str, pin) -> list[str]:
    """And its columns, with those of the half's modules."""
    pins = design.halves[side].pins
    return [pin(use.chip) for signal, use in sorted(pins.items()) if signal.startswith("col")] + [
        pin(pins[line].chip) for line in added_columns(design, side)]

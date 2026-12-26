"""What both firmwares need to know: every key's place and matrix position, the keymap in that order, and pins in text."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from itertools import groupby
from string import Template

from tuple_kb.core.firmware import Encoder, Layer
from tuple_kb.core.plugin import Plugin
from tuple_kb.core.resolver import Design, Half
from tuple_kb.core.schematic import MODULE_KEY

SIDE = {"lhs": "LEFT", "rhs": "RIGHT"}
MODIFIERS = frozenset(side + key for side in "LR" for key in ("Shift", "Ctrl", "Alt", "Gui"))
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
    """In reading order: a row of the lhs, the same row of the rhs. The modules' push buttons come last."""
    keyboard = design.keyboard
    rows = [list(row) for _, row in groupby(sorted(keyboard.keys, key=lambda k: (k.row, k.x)), key=lambda k: k.row)]
    wide = max(key.x for key in keyboard.keys) + GAP / 2 + 0.5
    halves = {"lhs": lambda x: x - wide, "rhs": lambda x: wide - x}
    found = [Position(side, k.row, k.col, place(k.x), -k.y, k.w, k.h, -k.rot if side == "lhs" else k.rot)
             for row in rows for side, place in halves.items() for k in (row if side == "lhs" else reversed(row))]
    found += [Position(side, *MODULE_KEY, halves[side]((bay.box.x0 + bay.box.x1) / 2 / design.pitch[0]),
                       -(bay.box.y0 + bay.box.y1) / 2 / design.pitch[1])
              for side in halves for bay in _bays_with_button(design, side)]
    left, top = min(p.x - p.w / 2 for p in found), min(p.y - p.h / 2 for p in found)
    return [Position(p.side, p.row, p.col, p.x - left, p.y - top, p.w, p.h, p.turn) for p in found]


def _bays_with_button(design: Design, side: str):
    for name, module in design.halves[side].modules.items():
        if module.needs.button:
            yield design.keyboard.bays[name]


def layers(design: Design) -> list[Layer]:
    """The keymap's, without those for a module that this build doesn't have."""
    fitted = {module.id for half in design.halves.values() for module in half.modules.values()}
    return [layer for layer in design.keyboard.layers if not layer.module or layer.module in fitted]


def names(design: Design, layer: Layer) -> list[str]:
    """The layer's keys, in the order of `positions`."""
    keys, places = layer.keys.split(), positions(design)
    buttons = [side for side in SIDE for _ in _bays_with_button(design, side)]
    if len(keys) != len(places) - len(buttons):
        raise ValueError(f"layer '{layer.name}' has {len(keys)} keys, the keyboard {len(places) - len(buttons)}")
    return keys + [layer.knobs[side][2] if side in layer.knobs else "___" for side in buttons]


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
    """What that half's knob does in the layer, turned left and turned right."""
    return layer.knobs.get(side, ("___", "___", "___"))[:2]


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


def words(design: Design, side: str, pin) -> dict[str, str]:
    """What the `$` words in a plugin's fragments stand for (`core/firmware.py`)."""
    out = {signal.value.replace("-", "_"): pin(use.chip) for signal, use in design.halves[side].pins.items()} | {"SIDE": SIDE[side]}
    for number, layer in enumerate(layers(design)):
        out[f"layer_{layer.name}"] = str(number)
        out[f"positions_{layer.name}"] = _numbers(name != "___" for name in names(design, layer))
    out["positions_held"] = _numbers(name in MODIFIERS or name.startswith("@") for name in names(design, layers(design)[0]))
    return out


def _numbers(which: Iterable[bool]) -> str:
    return " ".join(str(i) for i, one in enumerate(which) if one)


def pins(half: Half, kind: str, pin) -> list[str]:
    """The matrix's rows or columns, in order."""
    return [pin(use.chip) for signal, use in sorted(half.pins.items()) if signal.value.startswith(kind)]


def is_module(plugin: Plugin, half: Half) -> bool:
    return plugin.id in {module.id for module in half.modules.values()}


__all__ = ["GAP", "SIDE", "Position", "encoders", "filled", "is_module", "layers", "lines", "names", "pins", "positions", "turns", "words"]

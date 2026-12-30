"""What both firmwares need to know: every key's place and matrix position, the keymap in that order, and pins in text."""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from itertools import groupby
from math import ceil
from string import Template

from tuple_kb.build.firmware import keycodes
from tuple_kb.core.firmware import Contact, Layer, Qmk, Zmk
from tuple_kb.core.keyboard import Build
from tuple_kb.core.plugin import Kind, Plugin
from tuple_kb.core.resolver import Design, Half
from tuple_kb.core.schematic import MODULE_KEY

SIDES = ("lhs", "rhs")
TAP_MS = 400                                    # how long Enter, which scrolls while it is held, is still a tap
ABOVE = 1.0                                     # key pitches, from the keys to the row of those on modules, in the same pictures
BESIDE = 0.5                                    # and more room beside the push button, for the knob round it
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


def keys_of(module: Plugin) -> list[Contact]:
    """In reading order. On the rhs, where it goes in turned by half a turn, the last one is the first: core/bay.c sees to that."""
    return sorted(module.keys, key=lambda key: (-round(key.y, 1), key.x))


def key_count(module: Plugin) -> int:
    return len(module.keys) or module.chip_keys


def keys_on_modules(design: Design) -> list[str]:
    """Whose each is, of all modules one after the other. Each key has a place of its own in the keymap, on both halves."""
    return [module.id for module in design.modules for _ in range(key_count(module))]


def turns(design: Design, layer: Layer) -> list[tuple[str, str]]:
    """What the knob and then the sliders of a half's module do in a layer, turned left and right, in the order of core/bay.h. Nothing, if
    that is all as in the layer below. ZMK can't say it of one alone, so then those do as in the first layer."""
    first, here = ([one.knob[:2], *one.sliders] for one in (design.keyboard.layers[0], layer))
    below = (keycodes.BELOW, keycodes.BELOW)
    return [one if one != below else other for one, other in zip(here, first, strict=True)] if {*here} != {below} else []


def positions(design: Design) -> list[Position]:
    """In reading order: a row of the lhs, the same row of the rhs. Last come each half's places for modules: the push button, then the
    keys. Pictures show those above the half, in as many rows as they need."""
    keyboard = design.keyboard
    rows = [list(row) for _, row in groupby(sorted(keyboard.keys, key=lambda k: (k.row, k.x)), key=lambda k: k.row)]
    wide = max(key.x for key in keyboard.keys) + GAP / 2 + 0.5
    halves = {"lhs": lambda x: x - wide, "rhs": lambda x: wide - x}
    found = [Position(side, k.row, k.col, place(k.x), -k.y, k.w, k.h, -k.rot if side == "lhs" else k.rot)
             for row in rows for side, place in halves.items() for k in (row if side == "lhs" else reversed(row))]
    above = min(p.y - p.h / 2 for p in found) - ABOVE
    (row, column), count = MODULE_KEY, len(keys_on_modules(design))
    cells = [(row, column), *((n % design.matrix[0], design.matrix[1] + n // design.matrix[0]) for n in range(count))]
    for side in SIDES:
        first, last = (of(p.x for p in found if p.side == side) for of in (min, max))
        in_row = int(last - first - 2 * BESIDE)                     # beside the push button
        rows_up = ceil(count / in_row)
        found.append(Position(side, *cells[0], first + BESIDE, above - max(rows_up - 1, 0)))
        found += [Position(side, *cell, first + 2 * BESIDE + 1 + i % in_row, above - rows_up + 1 + i // in_row)
                  for i, cell in enumerate(cells[1:])]
    left, top = min(p.x - p.w / 2 for p in found), min(p.y - p.h / 2 for p in found)
    return [Position(p.side, p.row, p.col, p.x - left, p.y - top, p.w, p.h, p.turn) for p in found]


def first_key(design: Design, side: str) -> int:
    """Where the keys of that half's modules begin in `positions`."""
    return 2 * len(design.keyboard.keys) + SIDES.index(side) * (1 + len(keys_on_modules(design))) + 1


def columns(design: Design) -> int:
    """Of one half, as the firmware counts them: the matrix's own, and those for the keys of modules."""
    return design.matrix[1] + ceil(len(keys_on_modules(design)) / design.matrix[0])


def title(design: Design) -> str:
    """The firmware's own name: that of the first build with the same parts, whatever its modules are."""
    def rest(build: Build) -> Build:
        return replace(build, modules={})
    builds = design.keyboard.builds
    return next(name for name, build in builds.items() if rest(build) == rest(builds[design.build]))


def names(design: Design, layer: Layer) -> list[str]:
    """The layer's keys, in the order of `positions`."""
    keys = layer.keys.split()
    if len(keys) != 2 * len(design.keyboard.keys):
        raise ValueError(f"layer '{layer.name}' has {len(keys)} keys, the keyboard {2 * len(design.keyboard.keys)}")
    on_modules = [layer.knob[2], *(key for module in design.modules for key in _on_module(module, layer))]
    return keys + on_modules * len(SIDES)


def _on_module(module: Plugin, layer: Layer) -> list[str]:
    names = layer.modules.get(module.id, module.keymap.get(layer.name, "")).split() or [keycodes.BELOW] * key_count(module)
    if len(names) != key_count(module):
        raise ValueError(f"layer '{layer.name}' has {len(names)} keys for {module.id}, which has {key_count(module)}")
    return names


def lines(design: Design, codes: list[str], indent: str, separator: str) -> str:
    """The keymap as text, one line per row, its columns below each other."""
    places = positions(design)
    wide = max(map(len, codes)) + len(separator) + 1
    out = []
    for _, row in groupby(range(len(codes)), key=lambda i: places[i].side if i >= 2 * len(design.keyboard.keys) else places[i].row):
        cells = [codes[i] + (separator if i < len(codes) - 1 else "") for i in row]
        out.append(indent + "".join(cell.ljust(wide) for cell in cells).rstrip())
    return "\n".join(out)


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


def words(half: Half, pin) -> dict[str, str]:
    """What the `$` words in a plugin's fragments stand for (`core/firmware.py`)."""
    return {signal.value.replace("-", "_"): pin(use.chip) for signal, use in half.pins.items()}


def lacks(design: Design) -> tuple[str, ...]:
    """The beginnings of the names of keys that do nothing on this keyboard."""
    lights = any(plugin.kind is Kind.LIGHTING for half in design.halves.values() for plugin in half.plugins)
    return () if lights else (keycodes.LIGHT,)


def fragments(design: Design) -> dict[str, Qmk | Zmk]:
    """What each part adds to the firmware, by plugin. Of modules that is every one there is, like all else in here."""
    plugins = [plugin for half in design.halves.values() for plugin in half.plugins if plugin.kind is not Kind.MODULE]
    return {plugin.id: plugin.firmware[design.firmware] for plugin in (*plugins, *design.modules)}


def features(design: Design, side: str) -> frozenset[str]:
    """What the plugins of a half provide for others, such as a battery."""
    return frozenset().union(*(plugin.provides.features for plugin in design.halves[side].plugins))


def rows_of(design: Design, side: str, pin) -> list[str]:
    """The matrix's rows, in order."""
    return [pin(use.chip) for signal, use in sorted(design.halves[side].pins.items()) if signal.startswith("row")]


def columns_of(design: Design, side: str, pin) -> list[str]:
    """And its own columns, without those for the keys of modules."""
    return [pin(use.chip) for signal, use in sorted(design.halves[side].pins.items()) if signal.startswith("col")]

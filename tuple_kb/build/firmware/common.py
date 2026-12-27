"""What both firmwares need to know: every key's place and matrix position, the keymap in that order, and pins in text."""
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path
from string import Template

from tuple_kb.build.firmware.keycodes import CARTRIDGE
from tuple_kb.core import cartridge
from tuple_kb.core.firmware import Layer
from tuple_kb.core.keyboard import Box
from tuple_kb.core.resolver import Design, Half
from tuple_kb.core.schematic import MODULE_KEY
from tuple_kb.core.signals import SOCKET, Signal

SIDES = ("lhs", "rhs")
GAP = 1.0                                       # key pitches between the halves' bays, in pictures of the layout
MODIFIERS = frozenset(side + key for side in "LR" for key in ("Shift", "Ctrl", "Alt", "Gui"))
TYPING_MS = 200                                 # how long after a key a pointer can't switch the mouse layer on

# What every half keeps free for a cartridge: columns of the matrix after its own ones, the push button's position, and knobs
COLUMNS, ROWS, KNOBS = 6, 5, 3
POSITIONS = COLUMNS * ROWS + 1
LINES = {"GPIO1": Signal.GPIO1, "GPIO2": Signal.GPIO2, "SCLK": Signal.SCLK, "MOSI": Signal.MOSI, "MISO": Signal.MISO,
         "CS": Signal.MODULE_CS}
CODE = Path(__file__).parent / "cartridge"      # the C code that runs them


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
    """In reading order: a row of the lhs, the same row of the rhs. What is kept for cartridges comes last: the lhs's, then the rhs's."""
    keyboard = design.keyboard
    rows = [list(row) for _, row in groupby(sorted(keyboard.keys, key=lambda k: (k.row, k.x)), key=lambda k: k.row)]
    wide = _bay(design).x1 / design.pitch[0] + GAP / 2
    halves = {"lhs": lambda x: x - wide, "rhs": lambda x: wide - x}
    found = [Position(side, k.row, k.col, place(k.x), -k.y, k.w, k.h, -k.rot if side == "lhs" else k.rot)
             for row in rows for side, place in halves.items() for k in (row if side == "lhs" else reversed(row))]
    left, top = min(p.x - p.w / 2 for p in found), min(p.y - p.h / 2 for p in found)
    found += [p for side, place in halves.items() for p in _cartridge(design, side, place)]
    return [Position(p.side, p.row, p.col, p.x - left, p.y - top, p.w, p.h, p.turn) for p in found]


def _bay(design: Design) -> Box:
    (bay,) = design.keyboard.bays.values()
    return bay.box


def _cartridge(design: Design, side: str, place) -> list[Position]:
    """Drawn as a grid that fills the bay, with the push button as its lowest row. On the rhs it is turned by half a turn, keys and all."""
    bay = _bay(design)
    middle, top = place((bay.x0 + bay.x1) / 2 / design.pitch[0]), -bay.y1 / design.pitch[1]
    w, h = (bay.x1 - bay.x0) / design.pitch[0] / COLUMNS, (bay.y1 - bay.y0) / design.pitch[1] / (ROWS + 1)
    own_columns, turned = design.matrix[1], side == "rhs"
    out = []
    for row in range(ROWS):
        for column in range(COLUMNS):
            across, along = (COLUMNS - 1 - column, ROWS - 1 - row) if turned else (column, row)
            out.append(Position(side, row, own_columns + column, middle + (across + 0.5 - COLUMNS / 2) * w, top + (along + 0.5) * h, w, h))
    return [*out, Position(side, *MODULE_KEY, middle, top + (ROWS + 0.5) * h, COLUMNS * w, h)]


def layers(design: Design) -> tuple[Layer, ...]:
    found = design.keyboard.layers
    if tuple(layer.name for layer in found)[:len(cartridge.LAYERS)] != cartridge.LAYERS:
        raise ValueError(f"{design.keyboard.id}: its first layers have to be {', '.join(cartridge.LAYERS)}, as cartridges count on them")
    return found


def names(design: Design, layer: Layer) -> list[str]:
    """The layer's keys, in the order of `positions`."""
    keys, kept = layer.keys.split(), len(SIDES) * POSITIONS
    if len(keys) != 2 * len(design.keyboard.keys):
        raise ValueError(f"layer '{layer.name}' has {len(keys)} keys, the keyboard {2 * len(design.keyboard.keys)}")
    return keys + [CARTRIDGE] * kept


def lines(design: Design, codes: list[str], indent: str, separator: str) -> str:
    """The keymap as text, one line per row, its columns below each other. What is kept for the cartridges fills lines of its own."""
    places, own = positions(design), 2 * len(design.keyboard.keys)
    wide = [max(map(len, some)) + len(separator) + 1 for some in (codes[:own], codes[own:])]

    def line(i: int) -> tuple[int, ...]:
        half, kept = divmod(i - own, POSITIONS)
        return (half, kept // COLUMNS) if i >= own else (-1, places[i].row)
    out = []
    for _, row in groupby(range(len(codes)), key=line):
        cells = [codes[i] + (separator if i < len(codes) - 1 else "") for i in row]
        out.append(indent + "".join(cell.ljust(wide[len(out) > places[own - 1].row]) for cell in cells).rstrip())
    return "\n".join(out)


def mouse_layer_keeps(design: Design) -> list[int]:
    """The positions whose keys leave the mouse layer on: those that do something in it, those held with others, and the cartridges'."""
    base, mouse = (names(design, layers(design)[cartridge.LAYERS.index(name)]) for name in ("base", "mouse"))
    return [i for i, held in enumerate(base) if mouse[i] != "___" or held in MODIFIERS or held.startswith("@")]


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


def pins(half: Half, kind: str, pin) -> list[str]:
    """The matrix's rows or columns, in order."""
    return [pin(use.chip) for signal, use in sorted(half.pins.items()) if signal.value.startswith(kind)]


def port_pin(design: Design, signal: Signal) -> str:
    """The controller's pin for one of the module port's lines, whether this build's modules use it or not."""
    (hole,) = SOCKET[signal][0]
    return design.controller.provides.pins[hole].name


def code(firmware: str) -> dict[str, str]:
    """The C code for cartridges: what both firmwares share, and what fits it into this one."""
    return {f"cartridge/{file.relative_to(CODE).as_posix()}": file.read_text()
            for folder in ("core", firmware) for file in sorted((CODE / folder).glob("*.[ch]"))}

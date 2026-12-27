"""What a key or a knob does, by the names a keymap uses too, as numbers that both firmwares can turn into their own.

The numbers of keys are those of USB's HID usage tables: `KEYBOARD` is their keyboard page, `CONSUMER` their consumer page.
"""
from enum import IntEnum

LAYERS = ("base", "mouse", "fn", "system")                          # every keyboard's keymap starts with these
BELOW, NOTHING = "___", "xxx"


class Kind(IntEnum):
    BELOW, NOTHING, KEY, CONSUMER, MOUSE, LAYER = range(6)


MODIFIERS = ("LCtrl", "LShift", "LAlt", "LGui", "RCtrl", "RShift", "RAlt", "RGui")          # a bit each, in this order
KEYBOARD = {
    **{letter: 0x04 + i for i, letter in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")},
    **{digit: 0x1E + i for i, digit in enumerate("1234567890")},
    **{name: 0x28 + i for i, name in enumerate(("Enter", "Esc", "Bksp", "Tab", "Space", "-", "=", "[", "]", "\\"))},
    **{name: 0x33 + i for i, name in enumerate((";", "'", "`", ",", ".", "/", "Caps"))},
    **{f"F{n}": 0x39 + n for n in range(1, 13)}, **{f"F{n}": 0x5B + n for n in range(13, 25)},
    "PrtSc": 0x46,
    **{name: 0x49 + i for i, name in enumerate(("Ins", "Home", "PgUp", "Del", "End", "PgDn", "Right", "Left", "Down", "Up"))},
    **{name: 0xE0 + i for i, name in enumerate(MODIFIERS)},
}
CONSUMER = {"Mute": 0xE2, "VolUp": 0xE9, "VolDown": 0xEA, "Play": 0xCD, "Next": 0xB5, "Prev": 0xB6, "ScreenUp": 0x6F, "ScreenDown": 0x70}
MOUSE = {f"Mouse{n + 1}": n for n in range(3)}


def number(name: str) -> tuple[Kind, int]:
    """`A`, `LShift+A`, `Mute`, `Mouse1`, `@fn`, `___` or `xxx`."""
    fixed = {BELOW: (Kind.BELOW, 0), NOTHING: (Kind.NOTHING, 0)}
    if name in fixed:
        return fixed[name]
    if name.startswith("@"):
        return Kind.LAYER, _index(LAYERS, name[1:], f"there is no layer '{name[1:]}': {', '.join(LAYERS)}")
    for kind, names in ((Kind.CONSUMER, CONSUMER), (Kind.MOUSE, MOUSE)):
        if name in names:
            return kind, names[name]
    *modifiers, key = name.split("+")
    if key not in KEYBOARD:
        raise ValueError(f"a cartridge can't have a key called '{name}'")
    held = sum(1 << _index(MODIFIERS, one, f"'{one}' in '{name}' is not a modifier") for one in modifiers)
    if held & 0x0F and held & 0xF0:
        raise ValueError(f"'{name}' mixes the left and the right modifiers, which QMK can't")
    return Kind.KEY, held << 8 | KEYBOARD[key]


def name(kind: int, value: int) -> str:
    """The other way round."""
    if kind == Kind.KEY:
        held = [one for i, one in enumerate(MODIFIERS) if value >> 8 & 1 << i]
        return "+".join([*held, _name(KEYBOARD, value & 0xFF)])
    if kind == Kind.LAYER:
        return f"@{LAYERS[value]}"
    return {Kind.BELOW: BELOW, Kind.NOTHING: NOTHING}.get(kind) or _name({Kind.CONSUMER: CONSUMER, Kind.MOUSE: MOUSE}[kind], value)


def _name(names: dict[str, int], value: int) -> str:
    return next((one for one, number in names.items() if number == value), f"0x{value:02X}")


def _index(names: tuple[str, ...], one: str, problem: str) -> int:
    if one not in names:
        raise ValueError(problem)
    return names.index(one)

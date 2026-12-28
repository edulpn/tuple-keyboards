"""The keymap as a picture: every layer that says something, with what each key does written on it."""
import re
from pathlib import Path
from xml.sax.saxutils import escape

from tuple_kb.build.firmware import common, keycodes
from tuple_kb.core.firmware import Layer
from tuple_kb.core.resolver import Design

KEY, EDGE, TITLE = 54.0, 20.0, 34.0             # a key pitch, the space round a layer and the height of its title, in the picture's units
PAPER, CAP, HELD, QUIET, INK = "#ffffff", "#f1f1ee", "#ffe2b8", "#fafaf9", "#22262c"
SIGNS = {"Left": "←", "Down": "↓", "Up": "↑", "Right": "→", "VolUp": "Vol +", "VolDown": "Vol −", "Mouse1": "left click",
         "Mouse2": "right click", "Mouse3": "middle click", "WheelUp": "scroll up", "WheelDown": "scroll down", "PgUp": "Page up",
         "PgDn": "Page down", "ScreenUp": "screen +", "ScreenDown": "screen −", "Boot": "boot loader", "BtClear": "forget computer",
         "Output": "USB or Bt", "Unlock": "Studio unlock", "PtrSlower": "pointer slower", "PtrFaster": "pointer faster",
         "PtrScrollSlower": "scroll slower", "PtrScrollFaster": "scroll faster", "PtrLeft": "turn left", "PtrRight": "turn right",
         "PtrScrollFlip": "scroll flipped", "PtrReset": "pointer reset", "PtrPause": "typing pause"}


def picture(design: Design, folder: Path) -> list[Path]:
    file = folder / "keymap.svg"
    folder.mkdir(parents=True, exist_ok=True)
    file.write_text(drawn(design))
    return [file]


def drawn(design: Design) -> str:
    places = common.positions(design)
    wide, high = (max(at + size / 2 for at, size in some) * KEY + 2 * EDGE
                  for some in ([(p.x, p.w) for p in places], [(p.y, p.h) for p in places]))
    unused = {layer.name for layer in design.keyboard.layers if layer.for_pointer and keycodes.POINTER in common.lacks(design)}
    layers = [layer for layer in design.keyboard.layers if layer.name not in unused and set(layer.keys.split()) != {keycodes.BELOW}]
    each = high + TITLE
    shown = "".join(f'<g transform="translate(0 {i * each:.0f})">\n{_layer(design, layer)}</g>\n' for i, layer in enumerate(layers))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide:.0f} {len(layers) * each:.0f}" '
            f'font-family="Helvetica, Arial, sans-serif" text-anchor="middle">\n'
            f'<rect width="100%" height="100%" fill="{PAPER}"/>\n{shown}</svg>\n')


def _layer(design: Design, layer: Layer) -> str:
    out = f'<text x="{EDGE:.0f}" y="30" font-size="19" font-weight="bold" text-anchor="start" fill="{INK}">{layer.name}</text>\n'
    knobs = {2 * len(design.keyboard.keys) + i for i, (_, _, key, _) in enumerate(common.keys_on_modules(design)) if key.knob}
    for i, (at, name) in enumerate(zip(common.positions(design), common.names(design, layer), strict=True)):
        x, y = EDGE + at.x * KEY, EDGE + TITLE + at.y * KEY
        out += f'<g transform="translate({x:.1f} {y:.1f}){f" rotate({at.turn:g})" if at.turn else ""}">'
        out += _knob(layer) if i in knobs else _key(name, at.w * KEY - 4, at.h * KEY - 4)
        out += "</g>\n"
    return out


def _key(name: str, wide: float, high: float) -> str:
    tap, _, held = name.partition(keycodes.HELD) if keycodes.HELD in name else (name, "", name[1:] if name.startswith("@") else "")
    lines = [] if name in (keycodes.BELOW, keycodes.NOTHING) else [] if name.startswith("@") else _words(tap)
    fill = HELD if held else CAP if lines else QUIET
    out = f'<rect x="{-wide / 2:.1f}" y="{-high / 2:.1f}" width="{wide:.1f}" height="{high:.1f}" rx="6" fill="{fill}" stroke="#d5d5d0"/>'
    return out + _text([(line, INK) for line in lines] + [(word, "#a35a00") for word in (("hold:", held) if held else ())])


def _knob(layer: Layer) -> str:
    says = [(f"{sign} {' '.join(_words(name))}", INK) for sign, name in zip("↺↻⊙", layer.knob, strict=True) if name != keycodes.BELOW]
    return f'<circle r="{KEY * 0.85:.1f}" fill="{CAP if says else QUIET}" stroke="#d5d5d0"/>' + _text(says, 1.8)


def _words(name: str) -> list[str]:
    """`PtrScrollFlip` in three lines, and a sign or a plain word for what has one."""
    if name in SIGNS:
        return SIGNS[name].split(" ") if len(SIGNS[name]) > 6 else [SIGNS[name]]
    return re.findall(r"[A-Z][a-z]+", name) if name.startswith(keycodes.LIGHT) else [name]


def _text(lines: list[tuple[str, str]], room: float = 1.0) -> str:
    longest = max((len(line) for line, _ in lines), default=1)
    size = min(16.0, room * 82.0 / longest, 40.0 / max(len(lines), 1))
    return "".join(f'<text y="{(i - (len(lines) - 1) / 2) * size * 1.1 + size * 0.35:.1f}" font-size="{size:.1f}" fill="{colour}">'
                   f"{escape(line)}</text>" for i, (line, colour) in enumerate(lines))

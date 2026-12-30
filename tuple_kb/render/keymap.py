"""The keymap as a picture: every layer that says something, with what each key does written on it, and then what the modules do."""
import re
from pathlib import Path
from xml.sax.saxutils import escape

from tuple_kb.build.firmware import common, keycodes
from tuple_kb.core.firmware import Layer
from tuple_kb.core.resolver import Design

KEY, EDGE, TITLE = 54.0, 20.0, 34.0             # a key pitch, the space round a layer and the height of its title, in the picture's units
LABEL, LAYER, WAYS = 4.3, 1.3, 2.4              # in key pitches: a module's name, a layer's, and a knob or a slider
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
    places = common.positions(design)[:2 * len(design.keyboard.keys)]
    top = min(place.y - place.h / 2 for place in places)
    wide = max(place.x + place.w / 2 for place in places) * KEY + 2 * EDGE
    high = (max(place.y + place.h / 2 for place in places) - top) * KEY + 2 * EDGE
    layers = [layer for layer in design.keyboard.layers if set(layer.keys.split()) != {keycodes.BELOW}]
    each = high + TITLE
    blocks = [*(_layer(design, layer, places, top) for layer in layers), _modules(design)]
    shown = "".join(f'<g transform="translate(0 {i * each:.0f})">\n{block}</g>\n' for i, block in enumerate(blocks))
    end = len(layers) * each + TITLE + 2 * EDGE + len(_rows(design)) * KEY
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide:.0f} {end:.0f}" '
            f'font-family="Helvetica, Arial, sans-serif" text-anchor="middle">\n'
            f'<rect width="100%" height="100%" fill="{PAPER}"/>\n{shown}</svg>\n')


def _title(name: str) -> str:
    return f'<text x="{EDGE:.0f}" y="30" font-size="19" font-weight="bold" text-anchor="start" fill="{INK}">{name}</text>\n'


def _layer(design: Design, layer: Layer, places: list[common.Position], top: float) -> str:
    out = _title(layer.name)
    for at, name in zip(places, common.names(design, layer), strict=False):         # the modules' come after these
        x, y = EDGE + at.x * KEY, EDGE + TITLE + (at.y - top) * KEY
        out += f'<g transform="translate({x:.1f} {y:.1f}){f" rotate({at.turn:g})" if at.turn else ""}">'
        out += _key(name, at.w * KEY - 4, at.h * KEY - 4) + "</g>\n"
    return out


def _rows(design: Design) -> list[tuple[str, str, float, list[str]]]:
    """What each module does in each layer in which it does something of its own: its name, the layer's, how wide a part is,
    and a drawing of each."""
    found, on, titles = [], common.keys_on_modules(design), {module.id: module.title for module in design.modules}
    layers, first = design.keyboard.layers, common.first_key(design, common.SIDES[0])
    for layer in layers:
        if set(layer.knob) != {keycodes.BELOW}:
            found.append(("Knob", layer.name, WAYS, [_ways((sign, name)) for sign, name in zip("↺↻⊙", layer.knob, strict=True)]))
    for layer in layers:
        if {name for ways in layer.sliders for name in ways} - {keycodes.BELOW}:
            found.append(("Four sliders", layer.name, WAYS, [_ways(("↓", down), ("↑", up)) for down, up in layer.sliders]))
    for module in dict.fromkeys(on):
        for layer in layers:
            names = [name for name, its in zip(common.names(design, layer)[first:], on, strict=False) if its == module]
            if set(names) != {keycodes.BELOW}:
                found.append((titles[module].partition(" (")[0], layer.name, 1.0, [_key(name, KEY - 4, KEY - 4) for name in names]))
    return found


def _modules(design: Design) -> str:
    out, last = _title("modules"), ""
    for i, (title, layer, wide, drawings) in enumerate(_rows(design)):
        y = EDGE + TITLE + (i + 0.5) * KEY
        for x, says in ((0.0, title if title != last else ""), (LABEL, layer)):
            out += f'<text x="{EDGE + x * KEY:.1f}" y="{y + 5:.1f}" font-size="14" text-anchor="start" fill="{INK}">{escape(says)}</text>'
        out += "".join(f'<g transform="translate({EDGE + (LABEL + LAYER + (n + 0.5) * wide) * KEY:.1f} {y:.1f})">{drawing}</g>'
                       for n, drawing in enumerate(drawings)) + "\n"
        last = title
    return out


def _key(name: str, wide: float, high: float) -> str:
    tap, _, held = name.partition(keycodes.HELD) if keycodes.HELD in name else (name, "", name[1:] if name.startswith("@") else "")
    lines = [] if name in (keycodes.BELOW, keycodes.NOTHING) else [] if name.startswith("@") else _words(tap)
    fill = HELD if held else CAP if lines else QUIET
    out = f'<rect x="{-wide / 2:.1f}" y="{-high / 2:.1f}" width="{wide:.1f}" height="{high:.1f}" rx="6" fill="{fill}" stroke="#d5d5d0"/>'
    return out + _text([(line, INK) for line in lines] + [(word, "#a35a00") for word in (("hold:", held) if held else ())])


def _ways(*ways: tuple[str, str]) -> str:
    """A part that can go more than one way: a sign for each, and what it then does."""
    says = [(f"{sign} {' '.join(_words(name))}", INK) for sign, name in ways if name != keycodes.BELOW]
    wide = WAYS * KEY - 4
    box = f'<rect x="{-wide / 2:.1f}" y="{2 - KEY / 2:.1f}" width="{wide:.1f}" height="{KEY - 4:.1f}" rx="6" stroke="#d5d5d0" '
    return box + f'fill="{CAP if says else QUIET}"/>' + _text(says, WAYS)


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

"""The names a keymap uses, and what QMK and ZMK call them. None: that firmware has no such thing, so the key does nothing."""
from collections.abc import Collection

NOTHING, BELOW = "xxx", "___"
HELD = "/@"                             # `Enter/@scroll`: Enter if it is tapped, the layer while it is held
COMPUTERS = range(1, 6)                 # that ZMK remembers. Choosing one also leaves USB: `zmk.py` makes a macro of the two
_KEYS = {                               # name: QMK's after KC_, ZMK's after &kp
    **{letter: (letter, letter) for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"},
    **{digit: (digit, f"N{digit}") for digit in "1234567890"},
    **{f"F{n}": (f"F{n}", f"F{n}") for n in range(1, 25)},
    "Esc": ("ESC", "ESC"), "Tab": ("TAB", "TAB"), "Caps": ("CAPS", "CAPS"), "Space": ("SPC", "SPACE"), "Enter": ("ENT", "RET"),
    "Bksp": ("BSPC", "BSPC"), "Del": ("DEL", "DEL"), "Ins": ("INS", "INS"), "PrtSc": ("PSCR", "PSCRN"),
    "`": ("GRV", "GRAVE"), "-": ("MINS", "MINUS"), "=": ("EQL", "EQUAL"), "[": ("LBRC", "LBKT"), "]": ("RBRC", "RBKT"),
    "\\": ("BSLS", "BSLH"), ";": ("SCLN", "SEMI"), "'": ("QUOT", "SQT"), ",": ("COMM", "COMMA"), ".": ("DOT", "DOT"), "/": ("SLSH", "FSLH"),
    "LShift": ("LSFT", "LSHFT"), "LCtrl": ("LCTL", "LCTRL"), "LAlt": ("LALT", "LALT"), "LGui": ("LGUI", "LGUI"),
    "RShift": ("RSFT", "RSHFT"), "RCtrl": ("RCTL", "RCTRL"), "RAlt": ("RALT", "RALT"), "RGui": ("RGUI", "RGUI"),
    "Left": ("LEFT", "LEFT"), "Down": ("DOWN", "DOWN"), "Up": ("UP", "UP"), "Right": ("RGHT", "RIGHT"),
    "Home": ("HOME", "HOME"), "End": ("END", "END"), "PgUp": ("PGUP", "PG_UP"), "PgDn": ("PGDN", "PG_DN"),
    "Mute": ("MUTE", "C_MUTE"), "VolUp": ("VOLU", "C_VOL_UP"), "VolDown": ("VOLD", "C_VOL_DN"),
    "Play": ("MPLY", "C_PP"), "Next": ("MNXT", "C_NEXT"), "Prev": ("MPRV", "C_PREV"),
    "ScreenUp": ("BRIU", "C_BRI_UP"), "ScreenDown": ("BRID", "C_BRI_DN"),
}
_OTHER: dict[str, tuple[str | None, str | None]] = {
    BELOW: ("_______", "&trans"), NOTHING: ("XXXXXXX", "&none"),
    "Mouse1": ("MS_BTN1", "&mkp LCLK"), "Mouse2": ("MS_BTN2", "&mkp RCLK"), "Mouse3": ("MS_BTN3", "&mkp MCLK"),
    "WheelUp": ("MS_WHLU", "&msc SCRL_UP"), "WheelDown": ("MS_WHLD", "&msc SCRL_DOWN"),
    "Boot": ("QK_BOOT", "&bootloader"),
    **{f"Bt{n}": (None, f"&bt{n}") for n in COMPUTERS}, "BtClear": (None, "&bt BT_CLR"),               # over Bluetooth
    "Output": (None, "&out OUT_TOG"),                       # keys go to USB or to Bluetooth
    "Unlock": (None, "&studio_unlock"),                     # lets ZMK Studio change the keymap
    "RgbOn": ("RM_TOGG", None), "RgbNext": ("RM_NEXT", None), "RgbHue": ("RM_HUEU", None), "RgbSat": ("RM_SATU", None),
    "RgbUp": ("RM_VALU", None), "RgbDown": ("RM_VALD", None), "RgbFast": ("RM_SPDU", None),
}
# Of the pointing module that was moved last. In the order of pointing/core/tuning.h
_TUNE = ("PtrSlower", "PtrFaster", "PtrScrollSlower", "PtrScrollFaster", "PtrLeft", "PtrRight", "PtrScrollFlip", "PtrReset", "PtrPause")
_OTHER |= {name: (f"QK_KB_{n}", f"&tune {n}") for n, name in enumerate(_TUNE)}
NAMES = frozenset({*_KEYS, *_OTHER})
LIGHT, POINTER = "Rgb", "Ptr"           # what the names begin with that only a keyboard with that part has


def qmk(name: str, layers: Collection[str], lacks: tuple[str, ...] = ()) -> str:
    """`lacks`: the beginnings of names that mean nothing on this keyboard."""
    if name.startswith("@"):
        return f"MO({layer(name[1:], layers)})"
    if HELD in name:
        tap, held = name.split(HELD)
        return f"LT({layer(held, layers)}, {qmk(tap, layers, lacks)})"
    if name in _KEYS:
        return f"KC_{_KEYS[name][0]}"
    return _OTHER[NOTHING][0] if name.startswith(lacks) else _known(name)[0] or _OTHER[NOTHING][0]


def zmk(name: str, layers: Collection[str], lacks: tuple[str, ...] = ()) -> str:
    if name.startswith("@"):
        return f"&mo {layer(name[1:], layers)}"
    if HELD in name:
        tap, held = name.split(HELD)
        code = zmk(tap, layers, lacks)
        behaviour = {"&kp": "lt", "&mkp": "mouse_lt"}[code.split()[0]]
        return f"&{'' if POINTER in lacks else 'pointer_'}{behaviour} {layer(held, layers)} {code.split()[1]}"
    if name in _KEYS:
        return f"&kp {_KEYS[name][1]}"
    return _OTHER[NOTHING][1] if name.startswith(lacks) else _known(name)[1] or _OTHER[NOTHING][1]


def zmk_key(name: str) -> str | None:
    """The key alone, if it is one."""
    return _KEYS[name][1] if name in _KEYS else None


def layer(name: str, layers: Collection[str]) -> str:
    if name not in layers:
        raise ValueError(f"no layer '{name}'; there are {', '.join(layers)}")
    return f"L_{name.upper()}"


def _known(name: str) -> tuple[str | None, str | None]:
    if name not in _OTHER:
        raise ValueError(f"no key is called '{name}': see build/firmware/keycodes.py")
    return _OTHER[name]

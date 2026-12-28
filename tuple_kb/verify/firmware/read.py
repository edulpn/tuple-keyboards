"""Reads the source files of both firmwares, from their text alone."""
import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

SIDES = ("lhs", "rhs")
Layer = tuple[tuple[str, ...], tuple[tuple[str, str], ...]]     # the keys, in the layout's order; each knob turned left and right


@dataclass(frozen=True)
class Key:
    side: str
    row: str                                    # the chip's pins
    column: str
    x: float                                    # its middle, in key pitches
    y: float
    w: float


@dataclass(frozen=True)
class Knob:
    a: str
    b: str
    steps: float                                # of A and B, until the firmware counts one click


@dataclass(frozen=True)
class Pointer:
    """Of the code in build/firmware/pointing."""
    values: Mapping[str, str]                   # what settings.c says of the module
    lines: tuple[str, ...]                      # GPIO1, GPIO2, SCLK, MOSI, MISO, CS
    i2c: tuple[str, str]                        # SDA and SCL
    heard: bool                                 # what it reports gets to the computer
    hz: float                                   # the fastest that its sensor's clock can get, if it is one on SPI


@dataclass(frozen=True)
class Leds:
    pin: str
    order: tuple[Key | None, ...]
    split: tuple[int, ...]                      # how many each half has
    brightness: int                             # the most, of 255


@dataclass(frozen=True)
class Said:
    keys: tuple[Key, ...]
    layers: tuple[Layer, ...]
    numbered: tuple[str, ...]                   # the layers' names by their numbers, which the keys that switch layers use
    knobs: Mapping[str, Knob]
    pointers: Mapping[str, Pointer]
    rows: Mapping[str, list[str]]
    columns: Mapping[str, list[str]]
    joined: tuple[str, ...]                     # QMK: what of the link is switched on. ZMK: the halves that talk to the computer
    idle_low: bool = True                       # rows pulled down and all pins active high. QMK does it by itself
    link: tuple[str, str] = ("", "")            # TX and RX
    baud: int = 0
    hand: str = ""                              # the pin that says which half it is
    hand_pulled_up: bool = False
    leds: Leds | None = None
    nfc_freed: bool = False
    wakes: bool = False
    sleeps: bool = False


def qmk(files: Mapping[str, str]) -> Said:
    board = json.loads(_one(files, "keyboard.json"))
    code = next(text for name, text in files.items() if name.endswith(".c") and "keymap" not in name)
    defines = dict(re.findall(r"^#define (\w+) ?(.*)$", _one(files, "config.h"), re.MULTILINE))
    rules = dict(re.findall(r"^(\w+) = (.*)$", _one(files, "rules.mk", without="keymaps"), re.MULTILINE))
    lhs, split = board["matrix_pins"], board.get("split", {})
    pins = {"lhs": lhs, "rhs": split.get("matrix_pins", {}).get("right", lhs)}         # QMK's own rule
    row, column = ("rows", "cols") if board["diode_direction"] == "COL2ROW" else ("cols", "rows")
    rows, columns = ({side: pins[side][kind] for side in SIDES} for kind in (row, column))
    keys = {}
    for key in board["layouts"]["LAYOUT"]["layout"]:
        half, row = divmod(key["matrix"][0], len(lhs["rows"]))
        side = SIDES[half]
        w, h = key.get("w", 1), key.get("h", 1)
        pins = _at(rows[side], row), _at(columns[side], key["matrix"][1])
        keys[tuple(key["matrix"])] = Key(side, *pins, key["x"] + w / 2, key["y"] + h / 2, w)
    lhs = board.get("encoder", {}).get("rotary", [])
    rhs = split.get("encoder", {}).get("right", {}).get("rotary", lhs)      # QMK's own rule
    knobs = {side: Knob(knob["pin_a"], knob["pin_b"], knob.get("resolution", 4)) for side, some in zip(SIDES, (lhs, rhs), strict=True)
             for knob in some if knob["pin_a"] != "NO_PIN"}
    side = re.search(r"bool is_keyboard_left_impl\(void\) \{(.*?)\n\}", code, re.DOTALL)
    reads = re.search(r"return gpio_read_pin\((\w+)\);", side[1]) if side else None
    pin = reads[1] if reads else ""
    link = (defines.get("SERIAL_USART_TX_PIN", ""), defines.get("SERIAL_USART_RX_PIN", ""))
    joined = {"split": split.get("enabled"), "both ways at once": "SERIAL_USART_FULL_DUPLEX" in defines,
              "UART": rules.get("SERIAL_DRIVER") == "vendor", "USB tells which half is first": split.get("usb_detect", {}).get("enabled")}
    lights = board.get("rgb_matrix") if board["features"].get("rgb_matrix") else None
    leds = lights and Leds(board["ws2812"]["pin"], tuple(keys.get(tuple(led["matrix"])) for led in lights["layout"]),
                           tuple(lights.get("split_count", ())),
                           max(lights.get("max_brightness", 255), lights["default"].get("val", 255)))
    keymap = _one(files, "keymap.c")
    numbered = _numbered(re.findall(r"L_\w+", re.search(r"enum layers \{(.*?)\}", keymap)[1]))
    return Said(tuple(keys.values()), _qmk_layers(keymap), numbered, knobs, _qmk_pointers(files, defines),
                rows, columns, tuple(name for name, on in joined.items() if on),
                link=link, baud=int(defines.get("SERIAL_USART_SPEED", 0)), leds=leds,
                hand=pin, hand_pulled_up=bool(side) and f"gpio_set_pin_input_high({pin});" in side[1])


def _numbered(names: Iterable[str]) -> tuple[str, ...]:
    return tuple(name.removeprefix("L_").lower() for name in names)


def _qmk_layers(keymap: str) -> tuple[Layer, ...]:
    turns = dict(re.findall(r"\[(\w+)\] = \{ (ENCODER.*) \},", keymap))
    return tuple((tuple(code.strip() for code in re.split(r",(?![^(]*\))", codes)),
                  tuple(re.findall(r"ENCODER_CCW_CW\((\w+), (\w+)\)", turns.get(name, ""))))
                 for name, codes in re.findall(r"\[(\w+)\] = LAYOUT\((.*?)\n    \)", keymap, re.DOTALL))


def _settings(files: Mapping[str, str]) -> dict[str, dict[str, str]]:
    """What pointing/settings.c says, by half."""
    text = next((text for name, text in files.items() if name.endswith("pointing/settings.c")), "")
    known = {name: dict(re.findall(r"\.(\w+) = ([^,]+),", values)) for name, values in re.findall(
        r"static const pointing_t (\w+) = \{\n(.*?)\n\};", text, re.DOTALL)}
    used = re.search(r"pointing\[2\] = \{(\S+), (\S+)\};", text)
    return {side: known[name[1:]] for side, name in zip(SIDES, used.groups(), strict=True) if name != "NULL"} if used else {}


def _clock(files: Mapping[str, str]) -> float:
    """Of the driver that moves the pins itself, waiting for whole microseconds: up to one less than it asks for."""
    wait = next((re.search(r"#define HALF_CLOCK (\d+)", text) for name, text in files.items() if name.endswith("core/pmw3610.c")), None)
    return 1e6 / (2 * (int(wait[1]) - 1)) if wait and int(wait[1]) > 1 else float("inf")


def _qmk_pointers(files: Mapping[str, str], defines: Mapping[str, str]) -> dict[str, Pointer]:
    rules = _one(files, "rules.mk", without="keymaps")
    compiled = {f"SRC += {name[name.index('pointing/'):]}\n" for name in files if "/pointing/" in name and name.endswith(".c")}
    heard = (all(line in rules for line in {"POINTING_DEVICE_ENABLE = yes\n", "POINTING_DEVICE_DRIVER = custom\n", *compiled})
             and {"SPLIT_POINTING_ENABLE", "POINTING_DEVICE_COMBINED"} <= set(defines))
    lines = tuple(re.findall(r"\w+", defines.get("POINTING_LINES", "")))
    i2c = (defines.get("I2C1_SDA_PIN", ""), defines.get("I2C1_SCL_PIN", ""))
    return {side: Pointer(values, lines, i2c, heard, _clock(files)) for side, values in _settings(files).items()}


def zmk(files: Mapping[str, str]) -> Said:
    shared, layouts = _one(files, ".dtsi", without="-layouts"), _one(files, "-layouts.dtsi")
    halves = {side: _one(files, f"_{side}.overlay") for side in SIDES}
    settings = next(text for name, text in files.items() if name.startswith("config/") and name.endswith(".conf"))
    rows = {side: _pins(text, "row-gpios") for side, text in halves.items()}
    columns = {side: _pins(text, "col-gpios") for side, text in halves.items()}
    idle_low = all(_property(text, "row-gpios").count("(GPIO_ACTIVE_HIGH | GPIO_PULL_DOWN)") == len(rows[side])
                   and _property(text, "col-gpios").count("GPIO_ACTIVE_HIGH") == len(columns[side]) for side, text in halves.items())
    if 'diode-direction = "col2row"' not in shared:
        rows, columns = columns, rows
    offsets = {side: int((re.search(r"col-offset = <(\d+)>", text) or [0, 0])[1]) for side, text in halves.items()}
    where = [tuple(map(int, at)) for at in re.findall(r"RC\((\d+),(\d+)\)", shared)]
    shapes = [[int(value.strip("()")) / 100 for value in one.split()] for one in re.findall(r"<&key_physical_attrs ([^>]+)>", layouts)]
    keys = []
    for (row, column), (w, h, x, y, *_) in zip(where, shapes, strict=True):
        side = max((side for side in SIDES if offsets[side] <= column), key=offsets.get)
        keys.append(Key(side, _at(rows[side], row), _at(columns[side], column - offsets[side]), x + w / 2, y + h / 2, w))
    joined = re.findall(r"if SHIELD_\w+_(LHS|RHS)\n(?:(?!endif).)*?ZMK_SPLIT_ROLE_CENTRAL\n    default y",
                        _one(files, "Kconfig.defconfig"), re.DOTALL)
    keymap = _one(files, ".keymap")
    defined = sorted(re.findall(r"#define (L_\w+) (\d+)", keymap), key=lambda one: int(one[1]))
    return Said(tuple(keys), _zmk_layers(keymap), _numbered(name for name, _ in defined), _zmk_knobs(shared, halves),
                _zmk_pointers(files, shared, halves), rows, columns, tuple(side.lower() for side in joined), idle_low=idle_low,
                nfc_freed=bool(re.search(r"&uicr \{\s*nfct-pins-as-gpios;", shared)),
                wakes=bool(re.search(r"zmk,kscan-gpio-matrix[^}]*wakeup-source;", shared)), sleeps="CONFIG_ZMK_SLEEP=y" in settings)


def _zmk_layers(keymap: str) -> tuple[Layer, ...]:
    _, _, layers = keymap.partition('compatible = "zmk,keymap";')
    return tuple((tuple("&" + " ".join(code.split()) for code in codes.split("&")[1:]),
                  tuple(_zmk_turn(keymap, *turn) for turn in re.findall(r"<&(\w+) ?(\w*) ?(\w*)>", turns)))
                 for codes, turns in re.findall(r"\n            bindings = <(.*?)>;(.*?)\n        \};", layers, re.DOTALL))


def _zmk_turn(keymap: str, does: str, right: str, left: str) -> tuple[str, str]:
    """What a knob does in a layer, turned left and turned right. A tap on the wheel has to last for one of its steps, of one line."""
    if does == "inc_dec_kp":
        return f"&kp {left}", f"&kp {right}"
    node = _node(keymap, f"{does}: {does}")
    taps, every = (re.search(rf"{name} = <(\d+)>", some) for name, some in (("tap-ms", node), ("trigger-period-ms", _node(keymap, "&msc"))))
    out = []
    for code in re.findall(r"<(&[^>]+)>", _property(node, "bindings")):
        if speed := re.fullmatch(r"&msc MOVE_Y\((-?)(\d+)\)", code):
            once = taps and every and int(every[1]) <= int(taps[1]) < 2 * int(every[1]) and 1 <= int(speed[2]) * int(every[1]) / 1000 < 2
            code = f"&msc SCRL_{'DOWN' if speed[1] else 'UP'}" if once else f"{code}, not one step"
        out.append(code)
    return tuple(reversed(out)) if len(out) == 2 and "zmk,behavior-sensor-rotate" in node else ("nothing", "nothing")


def _zmk_knobs(shared: str, halves: Mapping[str, str]) -> dict[str, Knob]:
    out = {}
    for side, text in halves.items():
        if (on := _node(text, r"&encoder_\w+")) and 'status = "okay"' in on and "GPIO_PULL_UP" not in on:
            steps, clicks = (int(re.search(rf"{name} = <(\d+)>", some)[1]) for name, some in (
                ("steps", _node(shared, rf"encoder_{side}: \w+")), ("triggers-per-rotation", shared)))
            out[side] = Knob(_at(_pins(on, "a-gpios"), 0), _at(_pins(on, "b-gpios"), 0), steps / clicks)
    return out


def _zmk_pointers(files: Mapping[str, str], shared: str, halves: Mapping[str, str]) -> dict[str, Pointer]:
    """The half that talks to the computer has a listener for its own module, and the other one a way to it."""
    listens = {side for side, text in halves.items() if "device = <&pointing>;" in _node(text, "listener: listener")
               and 'compatible = "zmk,input-listener";' in text}
    on = "CONFIG_ZMK_POINTING=y" in next(text for name, text in files.items() if name.startswith("config/") and name.endswith(".conf"))
    out = {}
    for side, values in _settings(files).items():
        text = halves[side]
        node, bus = _node(text, "pointing: pointing"), _property(text, "psels").replace("\n", " ")
        passed_on = "device = <&pointing>;" in _node(text, f"&pointing_{side}") and f"pointing_{side}: pointing_{side}@" in shared
        pins = dict(re.findall(r"NRF_PSEL\(TWIM_(\w+), (\d, \d+)\)", bus))
        i2c = tuple("P{}.{:02d}".format(*map(int, pins.get(name, "9, 0").split(", "))) for name in ("SDA", "SCL"))
        heard = on and bool(listens) and (side in listens or passed_on) and ("on-rhs;" in node) == (side == "rhs")
        out[side] = Pointer(values, tuple(_pins(node, "line-gpios")), i2c, heard, _clock(files))
    return out


READERS = {"qmk": qmk, "zmk": zmk}


def _one(files: Mapping[str, str], end: str, without: str = " ") -> str:
    (text,) = (text for name, text in files.items() if name.endswith(end) and without not in name)
    return text


def _at(pins: list[str], i: int) -> str:
    return pins[i] if i < len(pins) else ""


def _node(text: str, name: str) -> str:
    """What is in a devicetree node, which has none inside it."""
    found = re.search(rf"{name} \{{(.*?)\}};", text, re.DOTALL)
    return found[1] if found else ""


def _property(text: str, name: str) -> str:
    found = re.search(rf"\b{name}\s*=(.*?);", text, re.DOTALL)
    return found[1] if found else ""


def _pins(text: str, name: str) -> list[str]:
    """The pins of a devicetree property, by the chip's names."""
    return [f"P{port}.{int(number):02d}" for port, number in re.findall(r"&gpio(\d) (\d+)", _property(text, name))]

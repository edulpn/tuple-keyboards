"""Reads the source files of both firmwares, from their text alone."""
import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

SIDES = ("lhs", "rhs")
TURNING = ("knob", "slider_1", "slider_2", "slider_3", "slider_4")          # on a half's module, in the order of core/bay.h
Layer = tuple[tuple[str, ...], tuple[tuple[str, str], ...]]     # the keys, in the layout's order; each knob turned left and right


@dataclass(frozen=True)
class Key:
    side: str
    row: str                                    # the chip's pins
    column: str
    x: float                                    # its middle, in key pitches
    y: float
    w: float
    number: int | None = None                   # of a key on a module: which of those of all modules, by core/bay.h


@dataclass(frozen=True)
class Bay:
    """Where the code in build/firmware/modules looks for a half's module."""
    lines: tuple[str, ...]                      # GPIO1, GPIO2, SCLK, MOSI, MISO, CS
    i2c: tuple[str, str]                        # SDA and SCL
    heard: bool                                 # what a pointer reports gets to the computer
    turns: bool                                 # and what a knob does
    hz: float                                   # the fastest that a sensor's clock can get, if it is one on SPI


@dataclass(frozen=True)
class Leds:
    pin: str
    order: tuple[Key | None, ...]
    split: tuple[int, ...]                      # how many each half has
    brightness: int                             # the most, of 255
    dimmed: int                                 # the same beside a module that draws a lot


@dataclass(frozen=True)
class Said:
    keys: tuple[Key, ...]
    layers: tuple[Layer, ...]
    numbered: tuple[str, ...]                   # the layers' names by their numbers, which the keys that switch layers use
    bays: Mapping[str, Bay]
    modules: tuple[Mapping[str, str], ...]      # what modules.c says of each module with resistors
    pointing: Mapping[str, Mapping[str, str]]   # and of each sensor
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
    split, own = board.get("split", {}), {name: re.findall(r"\w+", defines.get(name, "")) for name in ("HALF_ROWS", "HALF_COLUMNS")}
    rows, columns = ({side: own[name] for side in SIDES} for name in own)
    keys = {}
    for key in board["layouts"]["LAYOUT"]["layout"]:
        half, row = divmod(key["matrix"][0], len(own["HALF_ROWS"]))
        side, column = SIDES[half], key["matrix"][1]
        w, h = key.get("w", 1), key.get("h", 1)
        beyond = column - len(columns[side])                                # as modules/qmk/half.c counts them
        keys[tuple(key["matrix"])] = Key(side, _at(rows[side], row), _at(columns[side], column), key["x"] + w / 2, key["y"] + h / 2, w,
                                         beyond * len(rows[side]) + row if beyond >= 0 else None)
    side = re.search(r"bool is_keyboard_left_impl\(void\) \{(.*?)\n\}", code, re.DOTALL)
    reads = re.search(r"return gpio_read_pin\((\w+)\);", side[1]) if side else None
    pin = reads[1] if reads else ""
    link = (defines.get("SERIAL_USART_TX_PIN", ""), defines.get("SERIAL_USART_RX_PIN", ""))
    joined = {"split": split.get("enabled"), "both ways at once": "SERIAL_USART_FULL_DUPLEX" in defines,
              "UART": rules.get("SERIAL_DRIVER") == "vendor", "USB tells which half is first": split.get("usb_detect", {}).get("enabled")}
    lights = board.get("rgb_matrix") if board["features"].get("rgb_matrix") else None
    leds = lights and Leds(board["ws2812"]["pin"], tuple(keys.get(tuple(led["matrix"])) for led in lights["layout"]),
                           tuple(lights.get("split_count", ())),
                           max(lights.get("max_brightness", 255), lights["default"].get("val", 255)),
                           int(defines.get("DIMMED_BRIGHTNESS", 255)))
    keymap = _one(files, "keymap.c")
    numbered = _numbered(re.findall(r"L_\w+", re.search(r"enum layers \{(.*?)\}", keymap)[1]))
    return Said(tuple(keys.values()), _qmk_layers(keymap), numbered, _qmk_bays(files, defines, board),
                _modules(files), _pointing(files), rows, columns, tuple(name for name, on in joined.items() if on),
                link=link, baud=int(defines.get("SERIAL_USART_SPEED", 0)), leds=leds,
                hand=pin, hand_pulled_up=bool(side) and f"gpio_set_pin_input_high({pin});" in side[1])


def _numbered(names: Iterable[str]) -> tuple[str, ...]:
    return tuple(name.removeprefix("L_").lower() for name in names)


def _qmk_layers(keymap: str) -> tuple[Layer, ...]:
    turns = dict(re.findall(r"\[(\w+)\] = \{\n( *ENCODER.*?)\n    \},", keymap, re.DOTALL))
    return tuple((tuple(code.strip() for code in re.split(r",(?![^(]*\))", codes)),
                  tuple(re.findall(r"ENCODER_CCW_CW\((\w+), (\w+)\)", turns.get(name, ""))))
                 for name, codes in re.findall(r"\[(\w+)\] = LAYOUT\((.*?)\n    \)", keymap, re.DOTALL))


def _table(files: Mapping[str, str], name: str) -> str:
    text = next((text for file, text in files.items() if file.endswith("modules/modules.c")), "")
    found = re.search(rf"\b{name}\[\w*\] = \{{\n(.*?)\n\}};", text, re.DOTALL)
    return found[1] if found else ""


def _values(text: str) -> dict[str, str]:
    return dict(re.findall(r"\.(\w+) = (\{[^}]*\}|[^,}]+)", text))


def _modules(files: Mapping[str, str]) -> tuple[dict[str, str], ...]:
    return tuple(_values(line) for line in _table(files, "modules").splitlines())


def _pointing(files: Mapping[str, str]) -> dict[str, dict[str, str]]:
    sensors = re.findall(r"\[(\w+)\] = \{\n(.*?)\n    \}", _table(files, "pointing"), re.DOTALL)
    return {name.lower(): _values(values) for name, values in sensors}


def _clock(files: Mapping[str, str]) -> float:
    """Of the driver that moves the pins itself, waiting for whole microseconds: up to one less than it asks for."""
    wait = next((re.search(r"#define HALF_CLOCK (\d+)", text) for name, text in files.items() if name.endswith("core/pmw3610.c")), None)
    return 1e6 / (2 * (int(wait[1]) - 1)) if wait and int(wait[1]) > 1 else float("inf")


def _qmk_bays(files: Mapping[str, str], defines: Mapping[str, str], board: Mapping) -> dict[str, Bay]:
    """One firmware for both halves."""
    rules = _one(files, "rules.mk", without="keymaps")
    compiled = {f"SRC += {name[name.index('modules/'):]}\n" for name in files if "/modules/" in name and name.endswith(".c")}
    all_code = all(line in rules for line in compiled)
    heard = (all_code and all(line in rules for line in ("POINTING_DEVICE_ENABLE = yes\n", "POINTING_DEVICE_DRIVER = custom\n"))
             and {"SPLIT_POINTING_ENABLE", "POINTING_DEVICE_COMBINED"} <= set(defines))
    turns = (all_code and board["features"].get("encoder") and board.get("encoder", {}).get("driver") == "custom"
             and defines.get("NUM_ENCODERS_LEFT") == defines.get("NUM_ENCODERS_RIGHT") == str(len(TURNING)))
    lines = tuple(re.findall(r"\w+", defines.get("MODULE_LINES", "")))
    i2c = (defines.get("I2C1_SDA_PIN", ""), defines.get("I2C1_SCL_PIN", ""))
    return dict.fromkeys(SIDES, Bay(lines, i2c, heard, bool(turns), _clock(files)))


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
    first, keys = {side: int((re.search(r"first-key = <(\d+)>", text) or [0, 0])[1]) for side, text in halves.items()}, []
    for i, ((row, column), (w, h, x, y, *_)) in enumerate(zip(where, shapes, strict=True)):
        side = max((side for side in SIDES if offsets[side] <= column), key=offsets.get)
        pin = _at(columns[side], column - offsets[side])
        keys.append(Key(side, _at(rows[side], row), pin, x + w / 2, y + h / 2, w, None if pin else i - first[side]))
    joined = re.findall(r"if SHIELD_\w+_(LHS|RHS)\n(?:(?!endif).)*?ZMK_SPLIT_ROLE_CENTRAL\n    default y",
                        _one(files, "Kconfig.defconfig"), re.DOTALL)
    keymap = _one(files, ".keymap")
    defined = sorted(re.findall(r"#define (L_\w+) (\d+)", keymap), key=lambda one: int(one[1]))
    return Said(tuple(keys), _zmk_layers(keymap), _numbered(name for name, _ in defined), _zmk_bays(files, shared, halves),
                _modules(files), _pointing(files), rows, columns, tuple(side.lower() for side in joined), idle_low=idle_low,
                nfc_freed=bool(re.search(r"&uicr \{\s*nfct-pins-as-gpios;", shared)),
                wakes=bool(re.search(r"zmk,kscan-gpio-matrix[^}]*wakeup-source;", shared)), sleeps="CONFIG_ZMK_SLEEP=y" in settings)


def _zmk_layers(keymap: str) -> tuple[Layer, ...]:
    _, _, layers = keymap.partition('compatible = "zmk,keymap";')
    return tuple((tuple("&" + " ".join(code.split()) for code in codes.split("&")[1:]),
                  tuple(_zmk_turn(keymap, *turn) for turn in re.findall(r"<&(\w+) ?(\w*) ?(\w*)>", turns)))
                 for codes, turns in re.findall(r"\n            bindings = <(.*?)>;(.*?)\n        \};", layers, re.DOTALL))


def _zmk_turn(keymap: str, does: str, right: str, left: str) -> tuple[str, str]:
    """What a knob does in a layer, turned left and turned right. ZMK's own wheel would go on for as long as its key is down."""
    if does == "inc_dec_kp":
        return f"&kp {left}", f"&kp {right}"
    node = _node(keymap, f"{does}: {does}")
    steps = {"&wheel 1": "&msc SCRL_UP", "&wheel 0": "&msc SCRL_DOWN"} if "tuple,behavior-wheel" in _node(keymap, "wheel: wheel") else {}
    out = [steps.get(code, code) for code in re.findall(r"<(&[^>]+)>", _property(node, "bindings"))]
    return tuple(reversed(out)) if len(out) == 2 and "zmk,behavior-sensor-rotate" in node else ("nothing", "nothing")


def _zmk_bays(files: Mapping[str, str], shared: str, halves: Mapping[str, str]) -> dict[str, Bay]:
    """The half that talks to the computer has a listener for its own module, and the other one a way to it."""
    listens = {side for side, text in halves.items() if "device = <&bay>;" in _node(text, "listener: listener")
               and 'compatible = "zmk,input-listener";' in text}
    on = "CONFIG_ZMK_POINTING=y" in next(text for name, text in files.items() if name.startswith("config/") and name.endswith(".conf"))
    out = {}
    for side, text in halves.items():
        node, bus = _node(text, "bay: bay"), _property(text, "psels").replace("\n", " ")
        passed_on = "device = <&bay>;" in _node(text, f"&pointing_{side}") and f"pointing_{side}: pointing_{side}@" in shared
        pins = dict(re.findall(r"NRF_PSEL\(TWIM_(\w+), (\d, \d+)\)", bus))
        i2c = tuple("P{}.{:02d}".format(*map(int, pins.get(name, "9, 0").split(", "))) for name in ("SDA", "SCL"))
        heard = on and bool(listens) and (side in listens or passed_on) and ("on-rhs;" in node) == (side == "rhs")
        nodes = [_node(shared, f"{name}_{side}: {name}_{side}") for name in TURNING]
        turns = (all('compatible = "tuple,knob";' in node and f"which = <{n}>;" in node for n, node in enumerate(nodes))
                 and all('status = "okay"' in _node(text, f"&{name}_{side}") for name in TURNING)
                 and [f"{name}_{one}" for one in SIDES for name in TURNING] == re.findall(r"&(\w+)", _property(shared, "sensors"))
                 and "triggers-per-rotation = <360>;" in shared)            # clicks, as modules/zmk/knob.c counts them
        out[side] = Bay(tuple(_pins(node, "line-gpios")), i2c, heard, turns, _clock(files))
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

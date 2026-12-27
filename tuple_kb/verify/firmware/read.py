"""Reads the source files of both firmwares, from their text alone."""
import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

SIDES = ("lhs", "rhs")
Layer = tuple[tuple[str, ...], tuple[str, ...]]             # what the keys do, in the layout's order, and what the knobs do

# What each analog input of the nRF52840 is on, by its data sheet
AIN = {0: "P0.02", 1: "P0.03", 2: "P0.04", 3: "P0.05", 4: "P0.28", 5: "P0.29", 6: "P0.30", 7: "P0.31"}


@dataclass(frozen=True)
class Key:
    side: str
    row: str                                    # the chip's pins
    column: str                                 # or `kept`
    x: float                                    # its middle, in key pitches
    y: float
    w: float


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
    first_kept: int                             # the number of the first key that is kept for a cartridge
    lines: Mapping[str, list[str]]              # a cartridge's own, by half
    voltages: Mapping[str, list[str]]           # those of them that can be measured
    i2c: Mapping[str, tuple[str, str]]          # SDA and SCL
    one_line_hz: float                          # the fastest that a sensor's shared data line can get
    knobs: Mapping[str, int]                    # how many of each half's are heard
    pointers: tuple[str, ...]                   # the halves whose pointer moves the computer's
    rows: Mapping[str, list[str]]
    columns: Mapping[str, list[str]]
    joined: tuple[str, ...]                     # QMK: what of the link is switched on. ZMK: the halves that talk to the computer
    plain: bool = True                          # all pins are active high. In QMK they always are
    link: tuple[str, str] = ("", "")            # TX and RX
    baud: int = 0
    hand: str = ""                              # the pin that says which half it is
    hand_pulled_up: bool = False
    turned: tuple[str, ...] = ()                # the halves whose cartridge is turned by half a turn, as ZMK is told
    leds: Leds | None = None
    nfc_freed: bool = False
    wakes: bool = False
    sleeps: bool = False


def kept(column: int) -> str:
    """A column of the matrix that is one of a cartridge's, whatever line its description gives it."""
    return f"a cartridge's column {column}"


def qmk(files: Mapping[str, str]) -> Said:
    board = json.loads(_one(files, "keyboard.json"))
    code = next(text for name, text in files.items() if name.endswith(".c") and "keymap" not in name and "cartridge/" not in name)
    defines = dict(re.findall(r"^#define (\w+) ?(.*)$", _one(files, "config.h"), re.MULTILINE))
    rules = dict(re.findall(r"^(\w+) = (.*)$", _one(files, "rules.mk", without="keymaps"), re.MULTILINE))
    rows, columns = board["matrix_pins"]["rows"], board["matrix_pins"]["cols"]
    if board["diode_direction"] != "COL2ROW":
        rows, columns = columns, rows
    keys = {}
    for key in board["layouts"]["LAYOUT"]["layout"]:
        side, row = divmod(key["matrix"][0], len(board["matrix_pins"]["rows"]))
        w, h = key.get("w", 1), key.get("h", 1)
        keys[tuple(key["matrix"])] = Key(SIDES[side], _at(rows, row), _column(columns, key["matrix"][1]), key["x"] + w / 2,
                                         key["y"] + h / 2, w)
    split = board.get("split", {})
    side = re.search(r"bool is_keyboard_left_impl\(void\) \{(.*?)\n\}", code, re.DOTALL)
    reads = re.search(r"return gpio_read_pin\((\w+)\);", side[1]) if side else None
    pin = reads[1] if reads else ""
    link, i2c = ((defines.get(one, ""), defines.get(other, "")) for one, other in (
        ("SERIAL_USART_TX_PIN", "SERIAL_USART_RX_PIN"), ("I2C1_SDA_PIN", "I2C1_SCL_PIN")))
    joined = {"split": split.get("enabled"), "both ways at once": "SERIAL_USART_FULL_DUPLEX" in defines,
              "UART": rules.get("SERIAL_DRIVER") == "vendor", "USB tells which half is first": split.get("usb_detect", {}).get("enabled")}
    lights = board.get("rgb_matrix") if board["features"].get("rgb_matrix") else None
    leds = lights and Leds(board["ws2812"]["pin"], tuple(keys.get(tuple(led["matrix"])) for led in lights["layout"]),
                           tuple(lights.get("split_count", ())),
                           max(lights.get("max_brightness", 255), lights["default"].get("val", 255)))
    keymap = _one(files, "keymap.c")
    numbered = _numbered(re.findall(r"L_\w+", re.search(r"enum layers \{(.*?)\}", keymap)[1]))
    lines = re.findall(r"GP\d+", defines.get("CARTRIDGE_LINES", ""))
    return Said(tuple(keys.values()), _qmk_layers(keymap), numbered,
                next((i for i, key in enumerate(keys.values()) if key.column.startswith("a cartridge")), 0),
                dict.fromkeys(SIDES, lines), dict.fromkeys(SIDES, lines[:2]), dict.fromkeys(SIDES, i2c), _one_line_hz(files),
                _qmk_knobs(board, defines), _qmk_pointers(defines, rules), dict.fromkeys(SIDES, rows), dict.fromkeys(SIDES, columns),
                tuple(name for name, on in joined.items() if on), link=link, baud=int(defines.get("SERIAL_USART_SPEED", 0)), leds=leds,
                hand=pin, hand_pulled_up=bool(side) and f"gpio_set_pin_input_high({pin});" in side[1])


def _column(columns: list[str], i: int) -> str:
    return columns[i] if i < len(columns) else kept(i - len(columns))


def _numbered(names: Iterable[str]) -> tuple[str, ...]:
    return tuple(name.removeprefix("L_").lower() for name in names)


def _one_line_hz(files: Mapping[str, str]) -> float:
    """The code moves the pins itself and waits for whole microseconds, so it may wait for up to one less than it asks for."""
    wait = int(re.search(r"#define HALF_CLOCK (\d+)", _one(files, "core/pmw3610.c"))[1])
    return 1e6 / (2 * (wait - 1)) if wait > 1 else float("inf")


def _qmk_layers(keymap: str) -> tuple[Layer, ...]:
    turns = dict(re.findall(r"\[(\w+)\] = \{ (ENCODER.*) \},", keymap))
    return tuple((tuple(code.strip() for code in codes.split(",")),
                  tuple(re.findall(r"ENCODER_CCW_CW\((\w+, \w+)\)", turns.get(name, ""))))
                 for name, codes in re.findall(r"\[(\w+)\] = LAYOUT\((.*?)\n    \)", keymap, re.DOTALL))


def _qmk_knobs(board: Mapping, defines: Mapping[str, str]) -> dict[str, int]:
    if not board["features"].get("encoder") or board.get("encoder", {}).get("driver") != "custom":
        return {}
    return {side: int(defines.get(f"NUM_ENCODERS_{name}", 0)) for side, name in zip(SIDES, ("LEFT", "RIGHT"), strict=True)}


def _qmk_pointers(defines: Mapping[str, str], rules: Mapping[str, str]) -> tuple[str, ...]:
    """Without being told that both halves have one, QMK only listens to its own."""
    if (rules.get("POINTING_DEVICE_ENABLE"), rules.get("POINTING_DEVICE_DRIVER")) != ("yes", "custom"):
        return ()
    return SIDES if {"SPLIT_POINTING_ENABLE", "POINTING_DEVICE_COMBINED"} <= defines.keys() else ()


def zmk(files: Mapping[str, str]) -> Said:
    shared, layouts = _one(files, ".dtsi", without="-layouts"), _one(files, "-layouts.dtsi")
    halves = {side: _one(files, f"_{side}.overlay") for side in SIDES}
    settings = next(text for name, text in files.items() if name.startswith("config/") and name.endswith(".conf"))
    bays = {side: _node(text, "&half") for side, text in halves.items()}
    rows, columns, lines = ({side: _pins(text, f"{kind}-gpios") for side, text in bays.items()} for kind in ("row", "col", "line"))
    plain = all(text.count("GPIO_ACTIVE_HIGH>") == len(re.findall(r"<&gpio", text)) for text in bays.values())
    offsets = {side: int((re.search(r"col-offset = <(\d+)>", text) or [0, 0])[1]) for side, text in halves.items()}
    where = [tuple(map(int, at)) for at in re.findall(r"RC\((\d+),(\d+)\)", shared)]
    shapes = [[int(value.strip("()")) / 100 for value in one.split()] for one in re.findall(r"<&key_physical_attrs ([^>]+)>", layouts)]
    keys = []
    for (row, column), (w, h, x, y, *_) in zip(where, shapes, strict=True):
        side = max((side for side in SIDES if offsets[side] <= column), key=offsets.get)
        keys.append(Key(side, _at(rows[side], row), _column(columns[side], column - offsets[side]), x + w / 2, y + h / 2, w))
    joined = re.findall(r"if SHIELD_\w+_(LHS|RHS)\n(?:(?!endif).)*?ZMK_SPLIT_ROLE_CENTRAL\n    default y",
                        _one(files, "Kconfig.defconfig"), re.DOTALL)
    keymap = _one(files, ".keymap")
    defined = sorted(re.findall(r"#define (L_\w+) (\d+)", keymap), key=lambda one: int(one[1]))
    return Said(tuple(keys), _zmk_layers(keymap), _numbered(name for name, _ in defined),
                int((re.search(r"first-position = <(\d+)>", keymap) or [0, 0])[1]), lines,
                {side: _voltages(text, bays[side]) for side, text in halves.items()},
                {side: _zmk_i2c(text) for side, text in halves.items()},
                _one_line_hz(files), _zmk_knobs(shared, halves), _zmk_pointers(shared, halves, settings), rows, columns,
                tuple(side.lower() for side in joined), plain=plain, turned=tuple(side for side, text in bays.items() if "turned;" in text),
                nfc_freed=bool(re.search(r"&uicr \{\s*nfct-pins-as-gpios;", shared)),
                wakes=bool(re.search(r'"tuple,half"[^}]*wakeup-source;', shared)), sleeps="CONFIG_ZMK_SLEEP=y" in settings)


def _zmk_layers(keymap: str) -> tuple[Layer, ...]:
    return tuple((tuple("&" + " ".join(code.split()) for code in codes.split("&")[1:]), tuple(re.findall(r"<(&\w+)>", turns)))
                 for codes, turns in re.findall(r"\n            bindings = <(.*?)>;\s+sensor-bindings = (.*?);", keymap, re.DOTALL))


def _zmk_knobs(shared: str, halves: Mapping[str, str]) -> dict[str, int]:
    """Those that are switched on on their own half only, if ZMK has all of them in the order of their numbers."""
    names = re.findall(r"(knob_\w+): knob@(\d) \{[^}]*reg = <\2>;", shared)
    if re.findall(r"&(knob_\w+)", _property(shared, "sensors")) != [name for name, _ in sorted(names, key=lambda one: one[1])]:
        return {}
    on = {side: {name for name, _ in names if 'status = "okay"' in _node(text, f"&{name}")} for side, text in halves.items()}
    return {side: len(on[side]) for side in SIDES if all(name.startswith(f"knob_{side}_") for name in on[side])}


def _zmk_pointers(shared: str, halves: Mapping[str, str], settings: str) -> tuple[str, ...]:
    """The half on USB listens. What the other one reports comes to it through a node that both know."""
    listens = {side: _node(halves[SIDES[0]], f"listener_{side}: listener_{side}") for side in SIDES}
    heard = {"lhs": "device = <&pointer>;" in listens["lhs"] and "&cart_pointer 0" in listens["lhs"],
             "rhs": "device = <&pointer_rhs>;" in listens["rhs"] and "&cart_pointer 1" in listens["rhs"]
                    and "device = <&pointer>;" in _node(halves["rhs"], "&pointer_rhs")
                    and '"zmk,input-split"' in _node(shared, "pointer_rhs: pointer_rhs@0")}
    return tuple(side for side, is_heard in heard.items() if is_heard) if "CONFIG_ZMK_POINTING=y" in settings else ()


def _voltages(text: str, bay: str) -> list[str]:
    """The channels that the half names, and the pins that those are on."""
    inputs = dict(re.findall(r"channel@(\d) \{[^}]*input-positive = <NRF_SAADC_AIN(\d)>;", text))
    return [AIN[int(inputs[channel])] for channel in re.findall(r"&adc (\d)", _property(bay, "io-channels")) if channel in inputs]


def _zmk_i2c(text: str) -> tuple[str, str]:
    """Its pins awake and asleep have to be the same ones."""
    groups = [dict(re.findall(r"NRF_PSEL\(TWIM_(\w+), (\d, \d+)\)", group)) for group in re.findall(r"psels = ([^;]*);", text)]
    if not groups or any(group != groups[0] for group in groups):
        return "", ""
    sda, scl = (f"P{port}.{int(number):02d}" for port, number in (groups[0].get(name, "9, 0").split(", ") for name in ("SDA", "SCL")))
    return sda, scl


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

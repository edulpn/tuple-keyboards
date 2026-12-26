"""Reads the source files of both firmwares, from their text alone."""
import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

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
    ready: str                                  # empty: the firmware asks instead of waiting
    reset: str
    released: bool                              # from its reset
    turned: bool                                # by half a turn
    heard: bool                                 # what it reports gets to the computer


@dataclass(frozen=True)
class Spi:
    pins: tuple[str, str, str, str]             # SCLK, MOSI, MISO and chip select
    hz: float                                   # the fastest that its clock can get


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
    i2c: tuple[str, str] = ("", "")             # SDA and SCL
    spi: Mapping[str, Spi] = field(default_factory=dict)    # by half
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
    rows, columns = board["matrix_pins"]["rows"], board["matrix_pins"]["cols"]
    if board["diode_direction"] != "COL2ROW":
        rows, columns = columns, rows
    keys = {}
    for key in board["layouts"]["LAYOUT"]["layout"]:
        side, row = divmod(key["matrix"][0], len(board["matrix_pins"]["rows"]))
        w, h = key.get("w", 1), key.get("h", 1)
        keys[tuple(key["matrix"])] = Key(SIDES[side], _at(rows, row), _at(columns, key["matrix"][1]), key["x"] + w / 2, key["y"] + h / 2, w)
    split = board.get("split", {})
    lhs = board.get("encoder", {}).get("rotary", [])
    rhs = split.get("encoder", {}).get("right", {}).get("rotary", lhs)      # QMK's own rule
    knobs = {side: Knob(knob["pin_a"], knob["pin_b"], knob.get("resolution", 4)) for side, some in zip(SIDES, (lhs, rhs), strict=True)
             for knob in some if knob["pin_a"] != "NO_PIN"}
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
    return Said(tuple(keys.values()), _qmk_layers(keymap), numbered, knobs, _qmk_pointers(code, defines, rules),
                dict.fromkeys(SIDES, rows), dict.fromkeys(SIDES, columns), tuple(name for name, on in joined.items() if on),
                link=link, baud=int(defines.get("SERIAL_USART_SPEED", 0)), i2c=i2c, spi=_qmk_spi(code, defines), leds=leds,
                hand=pin, hand_pulled_up=bool(side) and f"gpio_set_pin_input_high({pin});" in side[1])


def _numbered(names: Iterable[str]) -> tuple[str, ...]:
    return tuple(name.removeprefix("L_").lower() for name in names)


def _qmk_layers(keymap: str) -> tuple[Layer, ...]:
    turns = dict(re.findall(r"\[(\w+)\] = \{ (ENCODER.*) \},", keymap))
    return tuple((tuple(code.strip() for code in codes.split(",")),
                  tuple(re.findall(r"ENCODER_CCW_CW\((\w+), (\w+)\)", turns.get(name, ""))))
                 for name, codes in re.findall(r"\[(\w+)\] = LAYOUT\((.*?)\n    \)", keymap, re.DOTALL))


def _qmk_pointers(code: str, defines: Mapping[str, str], rules: Mapping[str, str]) -> dict[str, Pointer]:
    out = {}
    for side, name, own in (("lhs", "LEFT", ""), ("rhs", "RIGHT", "!")):
        if f"POINTING_DEVICE_{name}" in defines:
            start = re.search(rf"if \({own}is_keyboard_left_impl\(\)\) \{{(.*?)\n    \}}", code, re.DOTALL) or re.search(
                r"bool pointing_device_driver_init\(void\) \{(.*?)\n\}", code, re.DOTALL)
            pulse = re.search(r"gpio_write_pin_low\((\w+)\);(.*)", start[1], re.DOTALL) if start else None
            asks = re.search(r"report_mouse_t pointing_device_driver_get_report\([^)]*\) \{[^}]*?if \(!gpio_read_pin\((\w+)\)\)", code)
            ready, reset = (defines.get(found[1], found[1]) if found else "" for found in (asks, pulse))
            out[side] = Pointer(ready, reset, bool(pulse) and f"gpio_set_pin_input_high({pulse[1]});" in pulse[2],
                                any(one.endswith("ROTATION_180") for one in defines),
                                rules.get("POINTING_DEVICE_ENABLE") == "yes" and "SPLIT_POINTING_ENABLE" in defines)
    return out


def _qmk_spi(code: str, defines: Mapping[str, str]) -> dict[str, Spi]:
    """Of a driver that moves the pins itself, waiting for whole microseconds: up to one less than it asks for."""
    pins = tuple(defines.get(f"TRACKBALL_{name}_PIN", "") for name in ("SCLK", "MOSI", "MISO", "CS"))
    wait = re.search(r"#define HALF_CLOCK (\d+)", code)
    if not all(pins) or not wait:
        return {}
    side = "lhs" if "POINTING_DEVICE_LEFT" in defines else "rhs"
    return {side: Spi(pins, 1e6 / (2 * (int(wait[1]) - 1)) if int(wait[1]) > 1 else float("inf"))}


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
                _zmk_pointers(shared, halves, settings), rows, columns, tuple(side.lower() for side in joined), idle_low=idle_low,
                spi={side: spi for side, text in halves.items() if (spi := _zmk_spi(text))},
                nfc_freed=bool(re.search(r"&uicr \{\s*nfct-pins-as-gpios;", shared)),
                wakes=bool(re.search(r"zmk,kscan-gpio-matrix[^}]*wakeup-source;", shared)), sleeps="CONFIG_ZMK_SLEEP=y" in settings)


def _zmk_layers(keymap: str) -> tuple[Layer, ...]:
    return tuple((tuple("&" + " ".join(code.split()) for code in codes.split("&")[1:]),
                  tuple((f"&kp {left}", f"&kp {right}") for right, left in re.findall(r"<&inc_dec_kp (\w+) (\w+)>", turns)))
                 for codes, turns in re.findall(r"\n            bindings = <(.*?)>;(.*?)\n        \};", keymap, re.DOTALL))


def _zmk_knobs(shared: str, halves: Mapping[str, str]) -> dict[str, Knob]:
    out = {}
    for side, text in halves.items():
        if (on := _node(text, r"&encoder_\w+")) and 'status = "okay"' in on and on.count("GPIO_PULL_UP") == 2:
            steps, clicks = (int(re.search(rf"{name} = <(\d+)>", some)[1]) for name, some in (
                ("steps", _node(shared, rf"encoder_{side}: \w+")), ("triggers-per-rotation", shared)))
            out[side] = Knob(_at(_pins(on, "a-gpios"), 0), _at(_pins(on, "b-gpios"), 0), steps / clicks)
    return out


def _zmk_pointers(shared: str, halves: Mapping[str, str], settings: str) -> dict[str, Pointer]:
    """The half on USB listens. What the other one reports comes to it through a node that both know."""
    out = {}
    for side, text in halves.items():
        if label := re.search(r"(\w+): \w+@\w+ \{[^}]*(rdy|irq)-gpios", text):
            own, listens = f"device = <&{label[1]}>", _node(halves[SIDES[0]], rf"(?:listener_{side}: |&)listener_{side}")
            heard = own in listens if side == SIDES[0] else (
                own in _node(text, f"&pointer_{side}") and 'status = "okay"' in listens
                and f"device = <&pointer_{side}>" in _node(shared, rf"listener_{side}: \w+"))
            held = re.search(r"&gpio(\d) \{\s+[\w-]+ \{\s+gpio-hog;\s+gpios = <(\d+) \(GPIO_ACTIVE_HIGH \| GPIO_PULL_UP\)>;\s+input;", text)
            reset = f"P{held[1]}.{int(held[2]):02d}" if held else _at(_pins(text, "reset-gpios"), 0)
            out[side] = Pointer(_at(_pins(text, f"{label[2]}-gpios"), 0), reset,
                                bool(held) or "GPIO_ACTIVE_LOW" in _property(text, "reset-gpios"),
                                any(f"{turn}-x;" in text and f"{turn}-y;" in text for turn in ("flip", "invert")),
                                heard and "CONFIG_ZMK_POINTING=y" in settings)
    return out


def _zmk_spi(text: str) -> Spi | None:
    """Its pins awake and asleep have to be the same ones."""
    groups = [dict(re.findall(r"NRF_PSEL\(SPIM_(\w+), (\d, \d+)\)", group)) for group in re.findall(r"psels = ([^;]*);", text)]
    hz = re.search(r"spi-max-frequency = <(\d+)>", text)
    if not groups or not hz or any(group != groups[0] for group in groups):
        return None
    pins = [f"P{port}.{int(number):02d}" for port, number in (groups[0].get(name, "9, 0").split(", ") for name in ("SCK", "MOSI", "MISO"))]
    return Spi((*pins, _at(_pins(text, "cs-gpios"), 0)), float(hz[1]))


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

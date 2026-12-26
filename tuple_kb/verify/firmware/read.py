"""Reads the source files of both firmwares, from their text alone."""
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass

SIDES = ("lhs", "rhs")


@dataclass(frozen=True)
class Key:
    side: str
    row: str                                    # the chip's pins
    column: str
    x: float                                    # its middle, in key pitches
    y: float
    w: float


@dataclass(frozen=True)
class Said:
    keys: tuple[Key, ...]
    knobs: Mapping[str, tuple[str, str]]        # side: A and B
    rows: Mapping[str, list[str]]
    columns: Mapping[str, list[str]]
    link: tuple[str, str] = ("", "")            # TX and RX
    baud: int = 0
    i2c: tuple[str, str] = ("", "")             # SDA and SCL
    hand: str = ""                              # the pin that says which half it is
    hand_pulled_up: bool = False
    nfc_freed: bool = False
    wakes: bool = False


def qmk(files: Mapping[str, str]) -> Said:
    board = json.loads(_one(files, "keyboard.json"))
    config, code = _one(files, "config.h"), next(text for name, text in files.items() if name.endswith(".c") and "keymap" not in name)
    rows, columns = board["matrix_pins"]["rows"], board["matrix_pins"]["cols"]
    if board["diode_direction"] != "COL2ROW":
        rows, columns = columns, rows
    keys = []
    for key in board["layouts"]["LAYOUT"]["layout"]:
        side, row = divmod(key["matrix"][0], len(board["matrix_pins"]["rows"]))
        w, h = key.get("w", 1), key.get("h", 1)
        keys.append(Key(SIDES[side], _at(rows, row), _at(columns, key["matrix"][1]), key["x"] + w / 2, key["y"] + h / 2, w))
    lhs = board.get("encoder", {}).get("rotary", [])
    rhs = board.get("split", {}).get("encoder", {}).get("right", {}).get("rotary", lhs)     # QMK's own rule
    knobs = {side: (knob["pin_a"], knob["pin_b"]) for side, some in zip(SIDES, (lhs, rhs), strict=True)
             for knob in some if knob["pin_a"] != "NO_PIN"}
    defines = dict(re.findall(r"^#define (\w+) ?(.*)$", config, re.MULTILINE))
    side = re.search(r"bool is_keyboard_left_impl\(void\) \{(.*?)\n\}", code, re.DOTALL)
    reads = re.search(r"return gpio_read_pin\((\w+)\);", side[1]) if side else None
    pin = reads[1] if reads else ""
    link, i2c = ((defines.get(one, ""), defines.get(other, "")) for one, other in (
        ("SERIAL_USART_TX_PIN", "SERIAL_USART_RX_PIN"), ("I2C1_SDA_PIN", "I2C1_SCL_PIN")))
    return Said(tuple(keys), knobs, dict.fromkeys(SIDES, rows), dict.fromkeys(SIDES, columns), link,
                int(defines.get("SERIAL_USART_SPEED", 0)), i2c, pin, bool(side) and f"gpio_set_pin_input_high({pin});" in side[1])


def zmk(files: Mapping[str, str]) -> Said:
    shared, layouts = _one(files, ".dtsi", without="-layouts"), _one(files, "-layouts.dtsi")
    halves = {side: _one(files, f"_{side}.overlay") for side in SIDES}
    rows = {side: _pins(text, "row-gpios") for side, text in halves.items()}
    columns = {side: _pins(text, "col-gpios") for side, text in halves.items()}
    if 'diode-direction = "col2row"' not in shared:
        rows, columns = columns, rows
    offsets = {side: int((re.search(r"col-offset = <(\d+)>", text) or [0, 0])[1]) for side, text in halves.items()}
    where = [tuple(map(int, at)) for at in re.findall(r"RC\((\d+),(\d+)\)", shared)]
    shapes = [[int(value.strip("()")) / 100 for value in one.split()] for one in re.findall(r"<&key_physical_attrs ([^>]+)>", layouts)]
    keys = []
    for (row, column), (w, h, x, y, *_) in zip(where, shapes, strict=True):
        side = max((side for side in SIDES if offsets[side] <= column), key=offsets.get)
        keys.append(Key(side, _at(rows[side], row), _at(columns[side], column - offsets[side]), x + w / 2, y + h / 2, w))
    knobs = {}
    for side, text in halves.items():
        if on := re.search(r"&encoder_\w+ \{(.*?)\n\};", text, re.DOTALL):
            knobs[side] = (_pins(on[1], "a-gpios")[0], _pins(on[1], "b-gpios")[0])
    return Said(tuple(keys), knobs, rows, columns, nfc_freed=bool(re.search(r"&uicr \{\s*nfct-pins-as-gpios;", shared)),
                wakes=bool(re.search(r"zmk,kscan-gpio-matrix[^}]*wakeup-source;", shared)))


READERS = {"qmk": qmk, "zmk": zmk}


def _one(files: Mapping[str, str], end: str, without: str = " ") -> str:
    (text,) = (text for name, text in files.items() if name.endswith(end) and without not in name)
    return text


def _at(pins: list[str], i: int) -> str:
    return pins[i] if i < len(pins) else ""


def _pins(text: str, name: str) -> list[str]:
    """The pins of a devicetree property, by the chip's names."""
    found = re.search(rf"{name}\s*=(.*?);", text, re.DOTALL)
    return [f"P{port}.{int(number):02d}" for port, number in re.findall(r"&gpio(\d) (\d+)", found[1])] if found else []

"""What has to be switched on for the parts to work, written down apart from what writes the files.

A build compiles without any of these, and then does nothing, or the wrong thing. Each is a pattern to look for in the file whose
name ends as given. `$side` is the half that the part is on."""
import re
from collections.abc import Iterator, Mapping
from typing import NamedTuple

from tuple_kb.core.plugin import Kind
from tuple_kb.core.resolver import Design


class Setting(NamedTuple):
    what: str
    file: str
    text: str


ALWAYS = {
    "qmk": (
        Setting("volume and brightness keys", "keyboard.json", r'"extrakey": true'),
        Setting("mouse keys", "keyboard.json", r'"mousekey": true'),
        Setting("500 mA from USB", "keyboard.json", r'"max_power": 500\b'),
    ),
    "zmk": (
        Setting("the matrix", ".dtsi", r"chosen \{[^}]*zmk,kscan = &kscan;"),
        Setting("the layout", ".dtsi", r"chosen \{[^}]*zmk,physical-layout = &layout;"),
        Setting("the layout's keys", ".dtsi", r"&layout \{[^}]*transform = <&transform>;[^}]*kscan = <&kscan>;"),
        Setting("the split, on both halves", "Kconfig.defconfig",
                r"if SHIELD_\w+_LHS \|\| SHIELD_\w+_RHS\s+config ZMK_SPLIT\s+default y"),
        Setting("a build for each half", "build.yaml", r"shield: \w+_lhs\n(?:.*\n)*.*shield: \w+_rhs\n"),
    ),
}
KNOB = {
    "qmk": (
        Setting("encoders", "keyboard.json", r'"encoder": true'),
        Setting("what the knob does", "default/rules.mk", r"ENCODER_MAP_ENABLE = yes"),
    ),
    "zmk": (
        Setting("encoders", "_$side.conf", r"CONFIG_EC11=y"),
        Setting("the encoder's interrupts", "_$side.conf", r"CONFIG_EC11_TRIGGER_GLOBAL_THREAD=y"),
        Setting("the knob among the sensors", ".dtsi", r"sensors = <&encoder_$side>;"),
    ),
}
LEDS = (
    Setting("the LEDs' driver", "keyboard.json", r'"ws2812": \{[^}]*"driver": "vendor"'),
    Setting("the cap on a stored brightness", ".c", r"void keyboard_post_init_kb\(void\) \{\s+if \(rgb_matrix_config\.hsv\.v > (\w+)\) \{"
            r"\s+rgb_matrix_config\.hsv\.v = \1;"),
)
POINTER = {
    "qmk": (
        Setting("16 bits for how far the pointer has gone", "config.h", r"#define MOUSE_EXTENDED_REPORT\n"),
        Setting("I2C", "rules.mk", r"I2C_DRIVER_REQUIRED = yes\n"),
        Setting("a fast I2C", "config.h", r"#define I2C1_CLOCK_SPEED 400000\n"),
    ),
    "zmk": (
        Setting("our code", "zephyr/module.yml", r"cmake: \.\n  kconfig: Kconfig\n  settings:\n    board_root: \.\n    dts_root: \."),
        Setting("the module's lines", "_$side.overlay", r'compatible = "tuple,pointing";[^}]*i2c = <&i2c0>;'),
        Setting("the module's I2C", "_$side.overlay",
                r'&i2c0 \{\s+status = "okay";[^}]*pinctrl-0 = <&pointing_bus>;[^}]*clock-frequency = <I2C_BITRATE_FAST>;'),
        Setting("I2C gives up in time", "_$side.conf", r"CONFIG_I2C_NRFX_TRANSFER_TIMEOUT=\d\d\n"),
        Setting("the keys that tune it", ".keymap", r'tune: tune \{\s+compatible = "tuple,behavior-tune";\s+#binding-cells = <1>;'),
    ),
}


def missing(design: Design, files: Mapping[str, str]) -> Iterator[str]:
    known = {"name": design.keyboard.id}
    for side, setting in dict.fromkeys(_needed(design)):
        end, wanted = (_filled(text, known | {"side": side}) for text in (setting.file, setting.text))
        if not any(re.search(wanted, text) for name, text in files.items() if name.endswith(end)):
            yield setting.what


def _filled(text: str, known: Mapping[str, str]) -> str:
    for word, value in known.items():
        text = text.replace(f"${word}", value)
    return text


def _needed(design: Design) -> Iterator[tuple[str, Setting]]:
    yield from (("", setting) for setting in ALWAYS[design.firmware])
    for side, half in design.halves.items():
        for module in half.modules.values():
            yield from ((side, setting) for setting in (KNOB[design.firmware] if module.encoder else ()))
            yield from ((side, setting) for setting in (POINTER[design.firmware] if module.pointer else ()))
        if any(plugin.kind is Kind.LIGHTING for plugin in half.plugins):
            yield from (("", setting) for setting in LEDS)

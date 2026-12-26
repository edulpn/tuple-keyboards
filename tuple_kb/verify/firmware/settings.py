"""What has to be switched on for the parts to work, written down apart from what writes the files.

A build compiles without any of these, and then does nothing, or the wrong thing. Each is a pattern to look for in the file whose
name ends as given. `$side` is the half that the part is on. A new module that needs more than a knob does adds its own."""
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
MODULES = {
    ("trackpad-tps43", "qmk"): (
        Setting("the trackpad's driver", "rules.mk", r"POINTING_DEVICE_DRIVER = azoteq_iqs5xx\n"),
        Setting("the trackpad's size", "config.h", r"#define AZOTEQ_IQS5XX_TPS43\n"),
        Setting("holding to drag", "config.h", r"#define AZOTEQ_IQS5XX_PRESS_AND_HOLD_ENABLE true\n"),
        Setting("time to reset in", ".c", r"write_pin_low\((GP\d+)\);\s+wait_ms\([1-9]\d*\);\s+gpio_set_pin_input_high\(\1\);"),
        Setting("letting go of its buttons", ".c", r"void housekeeping_task_kb\(void\) \{[^}]*\.buttons = 0;[^}]*set_report\("),
        Setting("a slower scroll", ".c", r"\*counts / (\d\d+);\s+\*counts -= whole \* \1;"),
        Setting("the slower scroll, both ways", ".c", r"report\.h = notches\(&\w+, report\.h\);\s+report\.v = notches\(&\w+, report\.v\);"),
    ),
    ("trackpad-tps43", "zmk"): (
        Setting("I2C", "config/$name.conf", r"CONFIG_I2C=y"),
        Setting("the module's I2C lines", "_$side.overlay", r'&pro_micro_i2c \{\s+status = "okay";'),
        Setting("the trackpad's driver and address", "_$side.overlay", r'@74 \{\s+compatible = "azoteq,iqs5xx";\s+reg = <0x74>;'),
        *(Setting(f"the trackpad's {name}", "_$side.overlay", rf"\n\s+{name};") for name in (
            "one-finger-tap", "two-finger-tap", "press-and-hold", "scroll")),
    ),
}


def missing(design: Design, files: Mapping[str, str]) -> Iterator[str]:
    for side, setting in dict.fromkeys(_needed(design)):
        end, wanted = (text.replace("$side", side).replace("$name", design.keyboard.id) for text in (setting.file, setting.text))
        if not any(re.search(wanted, text) for name, text in files.items() if name.endswith(end)):
            yield setting.what


def _needed(design: Design) -> Iterator[tuple[str, Setting]]:
    yield from (("", setting) for setting in ALWAYS[design.firmware])
    for side, half in design.halves.items():
        for module in half.modules.values():
            yield from ((side, setting) for setting in (KNOB[design.firmware] if module.encoder else ()))
            yield from ((side, setting) for setting in MODULES.get((module.id, design.firmware), ()))
        if any(plugin.kind is Kind.LIGHTING for plugin in half.plugins):
            yield from (("", setting) for setting in LEDS)

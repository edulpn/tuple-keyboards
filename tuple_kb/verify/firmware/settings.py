"""What has to be switched on for the parts to work, written down apart from what writes the files.

A build compiles without any of these, and then does nothing, or the wrong thing. Each is a pattern to look for in the file whose
name ends as given. `$mouse` is that layer's number, and `$leaves` are the keys that do something in it or are held with others."""
import re
from collections.abc import Iterator, Mapping
from typing import NamedTuple

from tuple_kb.build.firmware import common
from tuple_kb.core.plugin import Kind
from tuple_kb.core.resolver import Design

SIDES = ("lhs", "rhs")


class Setting(NamedTuple):
    what: str
    file: str
    text: str


ALWAYS = {
    "qmk": (
        Setting("volume and brightness keys", "keyboard.json", r'"extrakey": true'),
        Setting("mouse keys", "keyboard.json", r'"mousekey": true'),
        Setting("500 mA from USB", "keyboard.json", r'"max_power": 500\b'),
        Setting("our own key matrix", "keyboard.json", r'"matrix_pins": \{\s+"custom_lite": true'),
        Setting("what the knobs do", "default/rules.mk", r"ENCODER_MAP_ENABLE = yes"),
        *(Setting(f"QMK's {name.lower()} driver", "rules.mk", f"{name}_DRIVER_REQUIRED = yes") for name in ("I2C", "ANALOG")),
        Setting("a serial port to write a cartridge's chip", "rules.mk", "VIRTSER_ENABLE = yes"),
        Setting("the way to the other half's description", "config.h", r"#define SPLIT_TRANSACTION_IDS_KB CARTRIDGE_DESCRIPTION\n"),
        Setting("16 bits for how far a pointer has gone", "config.h", r"#define MOUSE_EXTENDED_REPORT\n"),
        Setting("the mouse layer once it moves", "config.h", r"#define POINTING_DEVICE_AUTO_MOUSE_ENABLE\n"),
        Setting("that layer's number", "config.h", r"#define AUTO_MOUSE_DEFAULT_LAYER $mouse\n"),
        Setting("no mouse layer between letters", "config.h", r"#define AUTO_MOUSE_DELAY [1-9]\d\d\n"),
    ),
    "zmk": (
        Setting("the matrix", ".dtsi", r"chosen \{[^}]*zmk,kscan = &half;"),
        Setting("the layout", ".dtsi", r"chosen \{[^}]*zmk,physical-layout = &layout;"),
        Setting("the layout's keys", ".dtsi", r"&layout \{[^}]*transform = <&transform>;[^}]*kscan = <&half>;"),
        Setting("the split, on both halves", "Kconfig.defconfig",
                r"if SHIELD_\w+_LHS \|\| SHIELD_\w+_RHS\s+config ZMK_SPLIT\s+default y"),
        Setting("a build for each half", "build.yaml", r"shield: \w+_lhs\n(?:.*\n)*.*shield: \w+_rhs\n"),
        *(Setting(f"the {side}'s I2C", f"_{side}.overlay", r'&i2c0 \{\s+status = "okay";\s+pinctrl-0 = <&cartridge_bus>;')
          for side in SIDES),
        *(Setting(f"a short wait for a chip that isn't there, on the {side}", f"_{side}.conf",
                  r"CONFIG_I2C_NRFX_TRANSFER_TIMEOUT=\d\d?\n") for side in SIDES),
        *(Setting(f"room for all of a cartridge's keys at once, on the {side}", f"_{side}.conf",
                  r"CONFIG_ZMK_KSCAN_EVENT_QUEUE_SIZE=(6[2-9]|[7-9]\d|\d{3,})\n") for side in SIDES),
        Setting("a detent for each degree", ".dtsi", r"triggers-per-rotation = <360>;"),
        Setting("one way for the rhs's input, as ZMK only finds the first", ".dtsi",
                r"\A(?:(?!zmk,input-split)[\s\S])*zmk,input-split(?:(?!zmk,input-split)[\s\S])*\Z"),
        Setting("the question for it", ".dtsi", r'cart_ask: cart_ask \{\s+compatible = "tuple,behavior-cartridge-ask";'),
        Setting("what a cartridge's keys do", ".keymap", r'compatible = "tuple,behavior-cartridge";[^}]*uses = <&kp &mkp &mo>;'),
        Setting("a serial port to write a cartridge's chip, on both halves", ".dtsi",
                r'tuple,cartridge-serial = &(\w+);(?:.*\n)*&zephyr_udc0 \{\s+\1: \1 \{\s+compatible = "zephyr,cdc-acm-uart";'),
        Setting("that port on USB, also in the half that has none from ZMK", "Kconfig",
                r"config TUPLE_CARTRIDGE_USB\n(?: .*\n)*?    default y\n(?: .*\n)*?    select USB_DEVICE_STACK\n    select USB_CDC_ACM\n"),
        Setting("no mouse layer between letters", "_lhs.overlay", r"&zip_temp_layer \{\s+require-prior-idle-ms = <[1-9]\d+>;"),
        Setting("the keys that leave the mouse layer on", "_lhs.overlay", r"excluded-positions = <$leaves>;"),
    ),
}
# What the code for cartridges has to do itself. The files are the same for every keyboard, but nothing else would notice
CODE = {
    "qmk": (
        Setting("the side, for a cartridge that is turned", "qmk/half.c", r"cartridge_init\(!is_keyboard_left\(\)\);"),
        Setting("the mouse layer, switched on", "qmk/pointing.c",
                r"void pointing_device_init_kb\(void\) \{\s+set_auto_mouse_enable\(true\);"),
    ),
    "zmk": (
        Setting("the side, for a cartridge that is turned", "zmk/half.c", r"cartridge_init\(ON_RHS\);"),
    ),
}
LEDS = (
    Setting("the LEDs' driver", "keyboard.json", r'"ws2812": \{[^}]*"driver": "vendor"'),
    Setting("the cap on a stored brightness", ".c", r"void keyboard_post_init_kb\(void\) \{\s+if \(rgb_matrix_config\.hsv\.v > (\w+)\) \{"
            r"\s+rgb_matrix_config\.hsv\.v = \1;"),
)
def missing(design: Design, files: Mapping[str, str]) -> Iterator[str]:
    layers = {layer.name: (i, common.names(design, layer)) for i, layer in enumerate(common.layers(design))}
    (_, base), (mouse, buttons) = layers["base"], layers["mouse"]
    leaves = [str(i) for i, held in enumerate(base) if buttons[i] != "___" or re.match(r"@|[LR](Shift|Ctrl|Alt|Gui)$", held)]
    known = {"$mouse": str(mouse), "$leaves": " ".join(leaves)}
    for setting in _needed(design):
        wanted = setting.text
        for word, value in known.items():
            wanted = wanted.replace(word, value)
        if not any(re.search(wanted, text) for name, text in files.items() if name.endswith(setting.file)):
            yield setting.what


def _needed(design: Design) -> Iterator[Setting]:
    yield from (*ALWAYS[design.firmware], *CODE[design.firmware])
    if any(plugin.kind is Kind.LIGHTING for half in design.halves.values() for plugin in half.plugins):
        yield from LEDS

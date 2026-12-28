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
        Setting("no key that wipes the settings while it is plugged in", "keyboard.json", r'"bootmagic": false'),
        Setting("a key that is held once another was tapped inside it", "keyboard.json", r'"tapping": \{\s*"permissive_hold": true'),
        Setting("time for a slow Enter", "keyboard.json", r'"tapping": \{[^}]*"term_per_key": true'),
        Setting("which is 0.4 s", ".c",
                r"get_tapping_term\([^)]*\) \{\s+return IS_QK_LAYER_TAP\(keycode\) && !IS_MOUSE_KEYCODE\([^;?]*\? 400 : TAP"),
        Setting("as many keys at once as there are", "keyboard.json", r'"host": \{\s*"default": \{\s*"nkro": true'),
        Setting("and the code for that", "keyboard.json", r'"features": \{[^}]*"nkro": true'),
        Setting("a half that started before the computer looks for USB again", "keyboard.json", r'"watchdog": true'),
        Setting("500 mA from USB", "keyboard.json", r'"max_power": 500\b'),
        Setting("time for a slow crystal to start", "config.h", r"#define PICO_XOSC_STARTUP_DELAY_MULTIPLIER 64\n"),
    ),
    "zmk": (
        Setting("our code", "zephyr/module.yml", r"cmake: \.\n  kconfig: Kconfig\n  settings:\n    board_root: \.\n    dts_root: \."),
        Setting("room for what moves while the radio is busy", ".conf", r"CONFIG_INPUT_QUEUE_MAX_MSGS=128\n"),
        Setting("the matrix", ".dtsi", r"chosen \{[^}]*zmk,kscan = &kscan;"),
        Setting("the layout", ".dtsi", r"chosen \{[^}]*zmk,physical-layout = &layout;"),
        Setting("the layout's keys", ".dtsi", r"&layout \{[^}]*transform = <&transform>;[^}]*kscan = <&kscan>;"),
        Setting("the split, on both halves", "Kconfig.defconfig",
                r"if SHIELD_\w+_LHS \|\| SHIELD_\w+_RHS\s+config ZMK_SPLIT\s+default y"),
        Setting("a build for each half", "build.yaml",
                r"board: nice_nano//zmk\n    shield: \w+_lhs\n(?:.*\n)*.*board: nice_nano//zmk\n    shield: \w+_rhs\n"),
        Setting("the halves by the names that they are built with", "Kconfig.shield", r"config SHIELD_(\w+)_LHS\n    def_bool "
                r"\$\(shields_list_contains,(?i:\1)_lhs\)\n\nconfig SHIELD_\1_RHS\n    def_bool \$\(shields_list_contains,(?i:\1)_rhs\)"),
        Setting("always the same ZMK", "west.yml", r"revision: [0-9a-f]{40}\n"),
        Setting("and the same way to build it", "build.yml", r"build-user-config\.yml@[0-9a-f]{40}\n"),
        Setting("sleep, but not before 2 hours", ".conf", r"CONFIG_ZMK_IDLE_SLEEP_TIMEOUT=7200000\n"),
        Setting("a mouse button that is a layer while it is held", ".keymap",
                r'mouse_lt: mouse_lt \{\s+compatible = "zmk,behavior-hold-tap";\s+#binding-cells = <2>;[^}]*'
                r'flavor = "balanced";\s+tapping-term-ms = <200>;\s+bindings = <&mo>, <&mkp>;'),
        Setting("a key that is held once another was tapped inside it, or after 0.4 s", ".keymap",
                r'\n&lt \{\s+flavor = "balanced";\s+tapping-term-ms = <400>;'),
        Setting("room for what comes from the other half", ".conf", r"CONFIG_ZMK_SPLIT_BLE_CENTRAL_POSITION_QUEUE_SIZE=32\n"),
        Setting("the names of the files to put on it", "build.yaml",
                r"_lhs\n    artifact-name: \w+_lhs\n(?:.*\n)*.*_rhs\n    artifact-name: \w+_rhs\n"),
        Setting("two free layers for Studio", ".keymap", r'(?:extra\d \{\s+status = "reserved";\s+\};\s+){2}\};\s+\};\s*$'),
        *(Setting(f"the key for computer {n}, which also leaves USB", ".keymap",
                  rf"bt{n}: bt{n} \{{\s+compatible = \"zmk,behavior-macro\";[^}}]*bindings = <&out OUT_BLE>, <&bt BT_SEL {n - 1}>;")
          for n in range(1, 6)),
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
        Setting("a knob that keeps up with a fast hand", ".keymap", r"\A(?![\s\S]*sensor-rotate\"[^}]*tap-ms = <(?!1>))"),
        Setting("the code for a knob that scrolls", "CMakeLists.txt",
                r"if\(CONFIG_TUPLE_WHEEL\)\n  target_sources\(app PRIVATE [^)]*/pointing/zmk/wheel\.c\)"),
        Setting("that code switched on", "Kconfig", r"config TUPLE_WHEEL\n    bool [^\n]*\n    default y\n"),
        Setting("the knob among the sensors", ".dtsi", r"sensors = <[^>]*&encoder_$side\b"),
    ),
}
LEDS = (
    Setting("dark while the computer sleeps", "keyboard.json", r'"rgb_matrix": \{(?s:.*)"sleep": true'),
    Setting("the LEDs' driver", "keyboard.json", r'"ws2812": \{[^}]*"driver": "vendor"'),
    Setting("the cap on a stored brightness", ".c", r"void keyboard_post_init_kb\(void\) \{\s+if \(rgb_matrix_config\.hsv\.v > (\w+)\) \{"
            r"\s+rgb_matrix_config\.hsv\.v = \1;"),
)
POINTER = {
    "qmk": (
        Setting("16 bits for how far the pointer has gone", "config.h", r"#define MOUSE_EXTENDED_REPORT\n"),
        Setting("no Enter that repeats while it scrolls", "config.h", r"#define QUICK_TAP_TERM 0\n"),
        Setting("I2C", "rules.mk", r"I2C_DRIVER_REQUIRED = yes\n"),
        Setting("a fast I2C", "config.h", r"#define I2C1_CLOCK_SPEED 400000\n"),
    ),
    "zmk": (
        Setting("our code for it", "CMakeLists.txt", r"if\(CONFIG_TUPLE_POINTING\)\n(?:  .*\n)*  target_sources\("),
        Setting("that code switched on", "Kconfig", r"config TUPLE_POINTING\n    bool [^\n]*\n    default y\n"),
        Setting("no Enter that repeats while it scrolls", ".keymap", r"\n&lt \{(?![^}]*quick-tap)[^}]*\};"),
        Setting("the module's lines", "_$side.overlay", r'compatible = "tuple,pointing";[^}]*i2c = <&i2c0>;'),
        Setting("the module's I2C", "_$side.overlay",
                r'&i2c0 \{\s+status = "okay";[^}]*pinctrl-0 = <&pointing_bus>;[^}]*clock-frequency = <I2C_BITRATE_FAST>;'),
        Setting("an I2C that rests while there is no module on it", "_$side.overlay", r"pointing_bus \{\s+group1 \{[^}]*bias-pull-up;"),
        Setting("I2C gives up in time", "_$side.conf", r"CONFIG_I2C_NRFX_TRANSFER_TIMEOUT=\d\d\n"),
        Setting("a layer that it knows of at once", ".keymap", r'pointer_lt: pointer_lt \{\s+compatible = "tuple,behavior-layer-tap";\s+'
                r'#binding-cells = <2>;[^}]*decides = <&lt>;'),
        Setting("the same for a mouse button", ".keymap", r'pointer_mouse_lt: pointer_mouse_lt \{\s+'
                r'compatible = "tuple,behavior-layer-tap";\s+#binding-cells = <2>;[^}]*decides = <&mouse_lt>;'),
        Setting("the keys that tune it", ".keymap", r'tune: tune \{\s+compatible = "tuple,behavior-tune";\s+#binding-cells = <1>;'),
    ),
}

SCREEN = {                                      # $width, $height and $address are the module's
    "qmk": (
        Setting("the screen's driver", "/rules.mk", r"OLED_ENABLE = yes\n"),
        Setting("the screen's code", "/rules.mk", r"SRC \+= screen\.c\n"),
        Setting("a screen of $width by $height", "config.h", r"#define OLED_DISPLAY_$widthX$height\n"),
        Setting("the screen's address", "config.h", r"#define OLED_DISPLAY_ADDRESS $address\n"),
        Setting("a fast I2C", "config.h", r"#define I2C1_CLOCK_SPEED 400000\n"),
        Setting("the layer on both halves", "config.h", r"#define SPLIT_LAYER_STATE_ENABLE\n"),
        Setting("caps lock on both halves", "config.h", r"#define SPLIT_LED_STATE_ENABLE\n"),
        Setting("on both halves when somebody last pressed a key", "config.h",
                r"(?s)\A(?!.*SPLIT_OLED_ENABLE).*#define SPLIT_ACTIVITY_ENABLE\n"),
        Setting("a screen that is lit by that", "screen.c", r"if \(last_input_activity_elapsed\(\) < JUST_NOW_MS\) oled_on\(\);"),
        Setting("the screen turned with the module", "screen.c", r"is_keyboard_left\(\) \? OLED_ROTATION_0 : OLED_ROTATION_180"),
    ),
    "zmk": (
        Setting("the display", "_$side.conf", r"CONFIG_ZMK_DISPLAY=y\n"),
        Setting("the display's driver", "_$side.conf", r"CONFIG_SSD1306=y\n"),
        Setting("drawing apart from everything else", "_$side.conf", r"CONFIG_ZMK_DISPLAY_WORK_QUEUE_DEDICATED=y\n"),
        Setting("the screen that is drawn on", "_$side.overlay", r"chosen \{\s+zephyr,display = &screen;"),
        Setting("the screen on I2C", "_$side.overlay", r'&pro_micro_i2c \{\s+status = "okay";\s+screen: ssd1306@3c \{\s+'
                r'compatible = "solomon,ssd1306fb";\s+reg = <$address>;\s+width = <$width>;\s+height = <$height>;'),
    ),
}
TURNED = {"lhs": r"segment-remap;\s+com-invdir;", "rhs": r"multiplex-ratio = <\d+>;\s+com-sequential;"}


def missing(design: Design, files: Mapping[str, str]) -> Iterator[str]:
    known = {"name": design.keyboard.id}
    for side, setting in dict.fromkeys(_needed(design)):
        end, wanted = (_filled(text, known | {"side": side}) for text in (setting.file, setting.text))
        if not any(re.search(wanted, text) for name, text in files.items() if name.endswith(end)):
            yield setting.what


def _filled(text: str, known: Mapping[str, object]) -> str:
    for word, value in known.items():
        text = text.replace(f"${word}", str(value))
    return text


def _needed(design: Design) -> Iterator[tuple[str, Setting]]:
    yield from (("", setting) for setting in ALWAYS[design.firmware])
    if design.firmware == "zmk":
        talks = next((side for side, half in design.halves.items() for module in half.modules.values() if module.pointer), "lhs")
        yield talks, Setting("Studio on the half that talks to the computer", "build.yaml", r"shield: \w+_$side\n    artifact-name: \w+\n"
                             r"    snippet: studio-rpc-usb-uart\n    cmake-args: -DCONFIG_ZMK_STUDIO=y\n")
        yield from ((side, Setting("half a second of movement while the link is busy", "_$side.conf",
                                   r"CONFIG_ZMK_INPUT_SPLIT_MSG_QUEUE_SIZE=128\n"))
                    for side, half in design.halves.items() if side != talks and any(module.pointer for module in half.modules.values()))
    for side, half in design.halves.items():
        for module in half.modules.values():
            yield from ((side, setting) for setting in (KNOB[design.firmware] if module.encoder else ()))
            yield from ((side, setting) for setting in (POINTER[design.firmware] if module.pointer else ()))
            if module.screen:
                known = {"width": module.screen.width, "height": module.screen.height, "address": f"0x{module.screen.address:02X}"
                         if design.firmware == "qmk" else f"0x{module.screen.address:x}"}
                yield from ((side, Setting(*(_filled(text, known) for text in setting))) for setting in SCREEN[design.firmware])
                if design.firmware == "qmk":
                    layers = ", ".join(f'"{layer.name}"' for layer in design.keyboard.layers)
                    yield "", Setting("the layers' names on the screen", "config.h", rf"#define SCREEN_LAYERS \{{ {layers} \}}\n")
                if design.firmware == "zmk":
                    yield side, Setting("the screen turned with the module", "_$side.overlay", TURNED[side])
        if any(plugin.kind is Kind.LIGHTING for plugin in half.plugins):
            yield from (("", setting) for setting in LEDS)

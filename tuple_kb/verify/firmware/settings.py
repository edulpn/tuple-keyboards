"""What has to be switched on for the parts to work, written down apart from what writes the files.

A build compiles without any of these, and then does nothing, or the wrong thing. Each is a pattern to look for in the file whose
name ends as given."""
import re
from collections.abc import Iterator, Mapping
from typing import NamedTuple

from tuple_kb.core.plugin import Kind
from tuple_kb.core.resolver import Design


class Setting(NamedTuple):
    what: str
    file: str
    text: str


def _code(text: str) -> str:
    """This code, however it is spread over lines."""
    return r"\s+".join(map(re.escape, text.split()))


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
LEDS = (
    Setting("dark while the computer sleeps", "keyboard.json", r'"rgb_matrix": \{(?s:.*)"sleep": true'),
    Setting("the LEDs' driver", "keyboard.json", r'"ws2812": \{[^}]*"driver": "vendor"'),
    Setting("the cap on a stored brightness", ".c", r"void keyboard_post_init_kb\(void\) \{\s+if \(rgb_matrix_config\.hsv\.v > (\w+)\) \{"
            r"\s+rgb_matrix_config\.hsv\.v = \1;"),
    Setting("less light beside a module that draws a lot", ".c", _code("rgb_t rgb_matrix_hsv_to_rgb(hsv_t hsv) { if (other_dims || "
            "bay_dims_leds()) hsv.v = (uint16_t)hsv.v * DIMMED_BRIGHTNESS / RGB_MATRIX_MAXIMUM_BRIGHTNESS; return hsv_to_rgb(hsv); }")),
    Setting("that until the other half has spoken", ".c", _code("static bool other_dims = true;")),
    Setting("what a half tells the other one", ".c", _code("to_tell(void) { return bay_dims_leds() ? DIMMED : FULL; }")),
    Setting("a half that is asked", ".c", _code("other_dims = *(const uint8_t *)in != FULL; *(uint8_t *)out = to_tell(); }")),
    Setting("a half that asks", ".c", _code("uint8_t ours = to_tell(), theirs = DIMMED; if (!is_transport_connected()) other_dims = true; "
            "else if (transaction_rpc_exec(TUPLE_DIMS, sizeof(ours), &ours, sizeof(theirs), &theirs)) other_dims = theirs != FULL; }")),
    Setting("the halves tell each other", ".c", _code("transaction_register_rpc(TUPLE_DIMS, on_asked);")),
    Setting("room for that between the halves", "config.h", r"#define SPLIT_TRANSACTION_IDS_KB TUPLE_DIMS\n"),
    Setting("a module that isn't known dims them too", "bay.c", _code("return module ? module->dims_leds : miso != STRAP_OPEN || "
            "cs != STRAP_OPEN;")),
)
MODULES = {                                     # whatever is in the bays
    "qmk": (
        Setting("our own scanner", "keyboard.json", r'"matrix_pins": \{\s*"custom_lite": true\s*\}'),
        Setting("what the knob does", "default/rules.mk", r"ENCODER_MAP_ENABLE = yes"),
        Setting("16 bits for how far the pointer has gone", "config.h", r"#define MOUSE_EXTENDED_REPORT\n"),
        Setting("no Enter that repeats while it scrolls", "config.h", r"#define QUICK_TAP_TERM 0\n"),
        Setting("I2C", "rules.mk", r"I2C_DRIVER_REQUIRED = yes\n"),
        Setting("a fast I2C", "config.h", r"#define I2C1_CLOCK_SPEED 400000\n"),
        Setting("room to store how both halves' pointers are tuned", "config.h", r"#define EECONFIG_KB_DATA_SIZE 16\n"),
        Setting("the layer on both halves", "config.h", r"#define SPLIT_LAYER_STATE_ENABLE\n"),
        Setting("caps lock on both halves", "config.h", r"#define SPLIT_LED_STATE_ENABLE\n"),
        Setting("on both halves when somebody last pressed a key", "config.h", r"#define SPLIT_ACTIVITY_ENABLE\n"),
    ),
    "zmk": (
        Setting("our code for it", "CMakeLists.txt", r"if\(CONFIG_TUPLE_MODULE\)\n(?:  .*\n)*  target_sources\("),
        Setting("that code switched on", "Kconfig", r"config TUPLE_MODULE\n    bool [^\n]*\n    default y\n"),
        Setting("no Enter that repeats while it scrolls", ".keymap", r"\n&lt \{(?![^}]*quick-tap)[^}]*\};"),
        *(Setting(f"{what}, {side}", f"_{side}.overlay", text) for side in ("lhs", "rhs") for what, text in (
            ("the module's lines", r'compatible = "tuple,module";[^}]*i2c = <&i2c0>;'),
            ("the module's I2C", r'&i2c0 \{\s+status = "okay";[^}]*pinctrl-0 = <&module_bus>;[^}]*clock-frequency = <I2C_BITRATE_FAST>;'),
            ("an I2C that rests while there is no module on it", r"module_bus \{\s+group1 \{[^}]*bias-pull-up;"))),
        Setting("I2C gives up in time", "config/tuple58.conf", r"CONFIG_I2C_NRFX_TRANSFER_TIMEOUT=\d\d\n"),
        Setting("whether caps lock is on", "config/tuple58.conf", r"CONFIG_ZMK_HID_INDICATORS=y\n"),
        Setting("what the other half's screen shows", ".keymap",
                r'show: show \{\s+compatible = "tuple,behavior-show";\s+#binding-cells = <1>;'),
        Setting("a layer that it knows of at once", ".keymap", r'pointer_lt: pointer_lt \{\s+compatible = "tuple,behavior-layer-tap";\s+'
                r'#binding-cells = <2>;[^}]*decides = <&lt>;'),
        Setting("the same for a mouse button", ".keymap", r'pointer_mouse_lt: pointer_mouse_lt \{\s+'
                r'compatible = "tuple,behavior-layer-tap";\s+#binding-cells = <2>;[^}]*decides = <&mouse_lt>;'),
        Setting("the keys that tune it", ".keymap", r'tune: tune \{\s+compatible = "tuple,behavior-tune";\s+#binding-cells = <1>;'),
        Setting("a knob that keeps up with a fast hand", ".keymap", r"\A(?![\s\S]*sensor-rotate\"[^}]*tap-ms = <(?!1>))"),
        Setting("Studio on the half that talks to the computer", "build.yaml", r"shield: \w+_rhs\n    artifact-name: \w+\n"
                r"    snippet: studio-rpc-usb-uart\n    cmake-args: -DCONFIG_ZMK_STUDIO=y\n"),
        Setting("half a second of movement while the link is busy", "_lhs.conf", r"CONFIG_ZMK_INPUT_SPLIT_MSG_QUEUE_SIZE=128\n"),
    ),
}


def missing(design: Design, files: Mapping[str, str]) -> Iterator[str]:
    lights = any(plugin.kind is Kind.LIGHTING for half in design.halves.values() for plugin in half.plugins)
    for setting in (*ALWAYS[design.firmware], *MODULES[design.firmware], *(LEDS if lights else ())):
        if not any(re.search(setting.text, text) for name, text in files.items() if name.endswith(setting.file)):
            yield setting.what

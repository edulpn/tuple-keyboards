"""The firmware's source files, and that the check against the half board finds a wrong one."""
import re
from dataclasses import replace
from functools import cache

import pytest

from tuple_kb.build import firmware
from tuple_kb.build.firmware import common, keycodes
from tuple_kb.core.firmware import Layer
from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.verify.firmware import compare

BUILDS = tuple(load_keyboards()["tuple58"].builds)
KEYS, KEYMAP, KNOB, POINTER = ("every key is on its switch's row and column", "every key and knob does what the keymap says",
                               "each knob is on its encoder's contacts", "each pointer is on its pins and heard")
LINK, HAND, LEDS = "the halves can talk", "each half knows its side", "the LEDs are the board's"
NFC, WAKES, SLEEPS, ON_USB = ("the NFC pins are ordinary ones", "any key wakes a sleeping half", "a half that isn't used goes to sleep",
                              "the half with the pointer talks to the computer")
TUNED, SETTINGS = "each pointer is set as its module says", "what the parts need is switched on"


SCREEN_LEFT, SCREEN_RIGHT, SCREENS = "knob-oled trackball-34", "knob-ec11 knob-oled", "knob-oled knob-oled"
KEYS_LEFT, KEYS_RIGHT, KEYS_BOTH = "keys-choc4 trackball-34", "knob-ec11 keys-choc4", "keys-choc4 keys-choc4"


@cache
def design(build):
    """`build` can go on with a module for each half."""
    name, *modules = build.split()
    keyboard, name = load_keyboards()["tuple58"].with_modules(name, dict(zip(("lhs", "rhs"), modules, strict=False)))
    return resolve(keyboard, name, load_plugins())


def failed(build, change=lambda name, text: text):
    d = design(build)
    files = {name: change(name, text) for name, text in firmware.SOURCES[d.firmware](d).items()}
    return {check.what for check in compare(d, files) if not check.ok}


@pytest.mark.parametrize("build", [*BUILDS, *(f"{build} {modules}" for build in ("wired", "wired-rgb", "wireless")
                                              for modules in (KEYS_LEFT, KEYS_RIGHT, KEYS_BOTH, SCREEN_LEFT, SCREEN_RIGHT, SCREENS))])
def test_it_matches_the_half_board(build):
    assert failed(build) == set()


FAULTS = [                                      # build, file, what is there, what a mistake would make of it, the check that finds it
    ("wired", "keyboard.json", '"GP20"', '"GP9"', KEYS),
    ("wired", "keyboard.json", '"GP29"', '"GP26"', KEYS),
    ("wired", "keyboard.json", "COL2ROW", "ROW2COL", KEYS),
    ("wired", "keyboard.json", '"GP28"', '"GP27"', KNOB),
    ("wired", "keyboard.json", '"pin_a": "NO_PIN"', '"pin_a": "GP28"', KNOB),
    ("wired", "keyboard.json", '"resolution": 2', '"resolution": 4', KNOB),
    ("wired", "keyboard.json", r'"enabled": true,(\s*"transport")', r'"enabled": false,\1', LINK),
    ("wired", "keyboard.json", r'("usb_detect": \{\s*"enabled": )true', r"\1false", LINK),
    (f"wired {KEYS_LEFT}", "keyboard.json", '"GP7"', '"GP6"', KEYS),
    (f"wired {KEYS_RIGHT}", "keyboard.json", '"GP6"', '"GP7"', KEYS),
    (f"wired {KEYS_BOTH}", "keymap.c", r"KC_VOLD,(\s*)KC_VOLU", r"KC_VOLU,\1KC_VOLD", KEYMAP),
    (f"wireless {KEYS_LEFT}", "_lhs.overlay", "&gpio0 11 ", "&gpio1 0 ", KEYS),
    (f"wireless {KEYS_RIGHT}", "_rhs.overlay", "col-offset = <8>", "col-offset = <6>", KEYS),
    (f"wired {SCREEN_LEFT}", "/rules.mk", "OLED_ENABLE = yes\n", "", SETTINGS),
    (f"wired {SCREEN_LEFT}", "config.h", "OLED_DISPLAY_ADDRESS 0x3C", "OLED_DISPLAY_ADDRESS 0x3D", SETTINGS),
    (f"wired {SCREEN_LEFT}", "config.h", "OLED_DISPLAY_128X32", "OLED_DISPLAY_128X64", SETTINGS),
    (f"wired {SCREEN_LEFT}", "config.h", "#define SPLIT_LAYER_STATE_ENABLE\n", "", SETTINGS),
    (f"wired {SCREEN_LEFT}", "config.h", "SPLIT_ACTIVITY_ENABLE\n", "SPLIT_ACTIVITY_ENABLE\n#define SPLIT_OLED_ENABLE\n", SETTINGS),
    ("wired", "keyboard.json", '"bootmagic": false', '"bootmagic": true', SETTINGS),
    ("wireless", ".keymap", "<&mo>, <&mkp>", "<&mkp>, <&mo>", SETTINGS),
    ("wireless", ".keymap", r'&lt \{[^}]*\};', "", SETTINGS),
    ("wireless", ".keymap", "tapping-term-ms = <400>;", "tapping-term-ms = <400>;\n    quick-tap-ms = <200>;", SETTINGS),
    ("wireless", ".keymap", "tapping-term-ms = <400>", "tapping-term-ms = <200>", SETTINGS),
    ("wired", "keyboard.json", '"term_per_key": true', '"term_per_key": false', SETTINGS),
    ("wired", "wired.c", r"\? 400 :", "? 200 :", SETTINGS),
    ("wired", "wired.c", "!IS_MOUSE", "IS_MOUSE", SETTINGS),
    ("wireless trackball-34", "_rhs.conf", "CONFIG_ZMK_INPUT_SPLIT_MSG_QUEUE_SIZE=128\n", "", SETTINGS),
    ("wireless", "Kconfig", r"(config TUPLE_POINTING\n[^\n]*\n    default )y", r"\1n", SETTINGS),
    ("wireless", "CMakeLists.txt", r"if\(CONFIG_TUPLE_POINTING\)", "if(CONFIG_TUPLE_POINTERS)", SETTINGS),
    ("wireless", ".keymap", '"balanced"', '"tap-preferred"', SETTINGS),
    ("wireless", "_rhs.conf", "CONFIG_ZMK_SPLIT_BLE_CENTRAL_POSITION_QUEUE_SIZE=32\n", "", SETTINGS),
    ("wired", "keyboard.json", '"permissive_hold": true', '"permissive_hold": false', SETTINGS),
    ("wired-trackball", "config.h", "#define QUICK_TAP_TERM 0\n", "", SETTINGS),
    ("wired", "keyboard.json", '"watchdog": true', '"watchdog": false', SETTINGS),
    ("wired", "keyboard.json", '"nkro": true', '"nkro": false', SETTINGS),
    ("wired-rgb", "keyboard.json", '"sleep": true', '"sleep": false', SETTINGS),
    (f"wired {SCREEN_LEFT}", "config.h", '"base", "fn"', '"fn", "base"', SETTINGS),
    ("wireless", "build.yaml", "    snippet: [^\n]*\n", "", SETTINGS),
    ("wireless", "build.yaml", "nice_nano//zmk", "nice_nano", SETTINGS),
    ("wireless", "CMakeLists.txt", "if\\(CONFIG_TUPLE_WHEEL\\)\n[^\n]*\n", "if(CONFIG_TUPLE_WHEEL)\n", SETTINGS),
    ("wireless", "Kconfig", "config TUPLE_WHEEL", "config TUPLE_WEEL", SETTINGS),
    ("wireless", "west.yml", "revision: [0-9a-f]+", "revision: main", SETTINGS),
    ("wireless", "build.yml", "yml@[0-9a-f]+", "yml@main", SETTINGS),
    ("wireless", "Kconfig.shield", "contains,tuple58_rhs", "contains,tuple85_rhs", SETTINGS),
    ("wireless", ".keymap", "tapping-term-ms = <200>", "tapping-term-ms = <2000>", SETTINGS),
    ("wireless", "tuple58.conf", "SLEEP_TIMEOUT=7200000", "SLEEP_TIMEOUT=72000", SETTINGS),
    ("wireless", "_rhs.overlay", "bias-pull-up;", "", SETTINGS),
    ("wireless", ".keymap", "decides = <&lt>", "decides = <&mouse_lt>", SETTINGS),
    ("wireless", ".keymap", "&pointer_lt L_SCROLL", "&lt L_SCROLL", KEYMAP),
    ("wireless", "build.yaml", "artifact-name: tuple58_wireless_rhs", "artifact-name: tuple58_wireless_lhs", SETTINGS),
    (f"wired {SCREEN_LEFT}", "screen.c", "OLED_ROTATION_0 : OLED_ROTATION_180", "OLED_ROTATION_180 : OLED_ROTATION_0", SETTINGS),
    (f"wireless {SCREEN_LEFT}", "_lhs.conf", "CONFIG_ZMK_DISPLAY=y\n", "", SETTINGS),
    (f"wireless {SCREEN_LEFT}", "_lhs.overlay", r"segment-remap;\s+com-invdir;", "", SETTINGS),
    (f"wireless {SCREEN_RIGHT}", "_rhs.overlay", "com-sequential;", "segment-remap; com-invdir; com-sequential;", SETTINGS),
    (f"wireless {SCREEN_RIGHT}", "_rhs.overlay", "zephyr,display = &screen;", "", SETTINGS),
    ("wired", "config.h", "PICO_XOSC_STARTUP_DELAY_MULTIPLIER 64\n", "", SETTINGS),
    ("wireless", ".keymap", 'status = "reserved";', "", SETTINGS),
    ("wireless", ".keymap", "OUT_BLE>, <&bt BT_SEL 3", "OUT_BLE>, <&bt BT_SEL 2", SETTINGS),
    ("wired", "config.h", "TX_PIN GP0", "TX_PIN GP1", LINK),
    ("wired", "config.h", "115200", "230400", LINK),
    ("wired", "config.h", "#define SERIAL_USART_FULL_DUPLEX\n", "", LINK),
    ("wired", "wired/rules.mk", "SERIAL_DRIVER = vendor\n", "", LINK),
    ("wired", "/wired.c", "GP16", "GP17", HAND),
    ("wired", "/wired.c", r"input_high\(GP16\)", "input(GP16)", HAND),
    ("wired", "/wired.c", "return gpio_read_pin", "return !gpio_read_pin", HAND),
    ("wired", "keymap.c", "KC_Q", "KC_W", KEYMAP),
    ("wired", "keymap.c", r"\(KC_VOLD, KC_VOLU\), ENCODER_CCW_CW\(_______, _______\)",
     "(_______, _______), ENCODER_CCW_CW(KC_VOLD, KC_VOLU)", KEYMAP),
    ("wired-rgb", "keyboard.json", '"max_brightness": 20', '"max_brightness": 255', LEDS),
    ("wired-rgb", "keyboard.json", r'"max_brightness": 20,', "", LEDS),
    ("wired-rgb", "keyboard.json", '"pin": "GP8"', '"pin": "GP7"', LEDS),
    ("wired-rgb", "keyboard.json", r'("split_count": \[\s*)29', r"\g<1>28", LEDS),
    ("wired-rgb", "keyboard.json", r'("rgb_matrix": \{.*?"layout": \[\s*\{\s*"matrix": \[\s*0,\s*)5', r"\g<1>0", LEDS),
    ("wireless", "_rhs.overlay", "&gpio1 11 ", "&gpio1 6 ", KEYS),
    ("wireless", "_rhs.overlay", "col-offset = <6>", "col-offset = <5>", KEYS),
    ("wireless", "_rhs.overlay", "GPIO_PULL_DOWN", "GPIO_PULL_UP", KEYS),
    ("wireless", "tuple58.dtsi", r"RC\(0,0\)", "RC(0,1)", KEYS),
    ("wireless", "_lhs.overlay", "a-gpios", "c-gpios", KNOB),
    ("wireless", "_lhs.overlay", r"a-gpios = <&gpio0 29", "a-gpios = <&gpio0 2", KNOB),
    ("wireless", "_lhs.overlay", r"(b-gpios = <&gpio\d \d+) GPIO_ACTIVE_HIGH", r"\1 (GPIO_ACTIVE_HIGH | GPIO_PULL_UP)", KNOB),
    ("wireless", ".keymap", "tap-ms = <1>", "tap-ms = <24>", SETTINGS),
    ("wireless", ".keymap", "tuple,behavior-wheel", "zmk,behavior-input-two-axis", KEYMAP),
    ("wireless", "tuple58.conf", "QUEUE_MAX_MSGS=128", "QUEUE_MAX_MSGS=16", SETTINGS),
    ("wired", "keyboard.json", '"default": {[^}]*}', '"default": {}', SETTINGS),
    ("wireless", ".keymap", "&wheel 0>, <&wheel 1", "&wheel 1>, <&wheel 0", KEYMAP),
    ("wired", "keymap.c", "MS_WHLU, MS_WHLD", "MS_WHLD, MS_WHLU", KEYMAP),
    ("wireless", "_lhs.overlay", 'status = "okay"', 'status = "disabled"', KNOB),
    ("wireless", "tuple58.dtsi", "steps = <60>", "steps = <80>", KNOB),
    ("wireless", "tuple58.dtsi", "triggers-per-rotation = <30>", "triggers-per-rotation = <15>", KNOB),
    ("wireless", ".keymap", "&kp Q", "&kp W", KEYMAP),
    ("wireless", ".keymap", "C_VOL_UP C_VOL_DN", "C_VOL_DN C_VOL_UP", KEYMAP),
    ("wireless", "tuple58.dtsi", "nfct-pins-as-gpios;", "", NFC),
    ("wireless", "tuple58.dtsi", "wakeup-source;", "", WAKES),
    ("wireless", "config/tuple58.conf", "CONFIG_ZMK_SLEEP=y\n", "", SLEEPS),
    ("wireless", "Kconfig.defconfig", "if SHIELD_TUPLE58_RHS\n", "if SHIELD_TUPLE58_LHS\n", ON_USB),
    ("wired", "keymap.c", "L_BASE, L_FN,", "L_FN, L_BASE,", KEYMAP),
    ("wired", "keyboard.json", '"encoder": true', '"encoder": false', SETTINGS),
    ("wired", "keyboard.json", '"mousekey": true', '"mousekey": false', SETTINGS),
    ("wired", "keyboard.json", '"extrakey": true', '"extrakey": false', SETTINGS),
    ("wired", "keyboard.json", '"max_power": 500', '"max_power": 100', SETTINGS),
    ("wired", "default/rules.mk", "ENCODER_MAP_ENABLE = yes\n", "", SETTINGS),
    ("wired-rgb", "/wired_rgb.c", r"void keyboard_post_init_kb.*?\n\}\n", "", SETTINGS),
    ("wired-rgb", "keyboard.json", r'("ws2812": \{.*?"driver": )"vendor"', r'\1"bitbang"', SETTINGS),
    ("wired-rgb", "keyboard.json", '"val": 20', '"val": 255', LEDS),
    ("wired-rgb", "keyboard.json", '"rgb_matrix": true', '"rgb_matrix": false', LEDS),
    ("wireless", ".keymap", "#define L_FN 1\n#define L_SYSTEM 2", "#define L_FN 2\n#define L_SYSTEM 1", KEYMAP),
    ("wireless", "_rhs.overlay", "gpio1 11 GPIO_ACTIVE_HIGH", "gpio1 11 GPIO_ACTIVE_LOW", KEYS),
    ("wireless", "_lhs.conf", "CONFIG_EC11=y\n", "", SETTINGS),
    ("wireless", "_lhs.conf", "CONFIG_EC11_TRIGGER_GLOBAL_THREAD=y\n", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "sensors = <&encoder_lhs>", "sensors = <>", SETTINGS),
    ("wireless", "tuple58.dtsi", "zmk,physical-layout = &layout;", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "zmk,kscan = &kscan;", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "transform = <&transform>;", "", SETTINGS),
    ("wireless", "Kconfig.defconfig", r"config ZMK_SPLIT\n    default y", "config ZMK_SPLIT\n    default n", SETTINGS),
    ("wireless", "build.yaml", "tuple58_rhs", "tuple58_lhs", SETTINGS),
    ("wired", "config.h", "#define SPLIT_POINTING_ENABLE\n", "", POINTER),
    ("wired", "config.h", "#define POINTING_DEVICE_COMBINED\n", "", POINTER),
    ("wired", "config.h", "LINES { GP28, GP27,", "LINES { GP27, GP28,", POINTER),
    ("wired", "config.h", "SCL_PIN GP3", "SCL_PIN GP5", POINTER),
    ("wired", "wired/rules.mk", "DRIVER = custom", "DRIVER = pmw3360", POINTER),
    ("wired", "wired/rules.mk", r"SRC \+= pointing/core/use.c\n", "", POINTER),
    ("wired", "settings.c", r"\{NULL, &rhs\}", "{&rhs, NULL}", POINTER),
    ("wired", "settings.c", r"\.turn = 2", ".turn = 0", TUNED),
    ("wired", "settings.c", "_IQS5XX", "_PMW3610", TUNED),
    ("wired", "settings.c", r"\.taps = true", ".taps = false", TUNED),
    ("wired-trackball", "config.h", "GP4, GP5", "GP5, GP4", POINTER),
    ("wired-trackball", "core/pmw3610.c", "HALF_CLOCK 2", "HALF_CLOCK 1", POINTER),
    ("wired-trackball", "settings.c", r"scroll_layers = 1 << 1", "scroll_layers = 1 << 2", TUNED),
    ("wired-trackball", "settings.c", r"slow_layers = 1 << 2", "slow_layers = 0", TUNED),
    ("wired-trackball", "settings.c", r"\.cpi = 1600", ".cpi = 800", TUNED),
    ("wired-trackball", "settings.c", "on_battery = false", "on_battery = true", TUNED),
    ("wired-trackball", "config.h", "#define MOUSE_EXTENDED_REPORT\n", "", SETTINGS),
    ("wired-trackball", "keymap.c", "MS_BTN3", "MS_BTN2", KEYMAP),
    ("wired-trackball", "keymap.c", "QK_KB_1", "QK_KB_2", KEYMAP),
    ("wired", "wired/rules.mk", "I2C_DRIVER_REQUIRED = yes\n", "", SETTINGS),
    ("wireless", "_rhs.overlay", r"= <&gpio0 29 (GPIO_ACTIVE_HIGH>\s+, )<&gpio0 2 ", r"= <&gpio0 2 \1<&gpio0 29 ", POINTER),
    ("wireless", "_rhs.overlay", "TWIM_SDA, 0, 17", "TWIM_SDA, 0, 20", POINTER),
    ("wireless", "_rhs.overlay", "on-rhs;", "", POINTER),
    ("wireless", "_rhs.overlay", r"listener: listener \{.*?\};", "", POINTER),
    ("wireless", "config/tuple58.conf", "CONFIG_ZMK_POINTING=y\n", "", POINTER),
    ("wireless", "settings.c", "on_battery = true", "on_battery = false", TUNED),
    ("wireless", "_rhs.overlay", r'(&i2c0 \{\s+status = )"okay"', r'\1"disabled"', SETTINGS),
    ("wireless", "_rhs.conf", r"CONFIG_I2C_NRFX_TRANSFER_TIMEOUT=10\n", "", SETTINGS),
    ("wireless", "module.yml", "  cmake: .\n", "", SETTINGS),
    ("wireless", ".keymap", r"tuple,behavior-tune", "tuple,behavior-tone", SETTINGS),
]


@pytest.mark.parametrize("build, end, old, new, found", FAULTS)
def test_a_fault_is_found(build, end, old, new, found):
    def change(name, text):
        if not name.endswith(end) or end.startswith(("keymap.c", "default/")) != ("keymaps" in name):
            return text
        changed = re.sub(old, new, text, flags=re.DOTALL)
        assert changed != text
        return changed
    assert found in failed(build, change)


# What the two firmwares call the keys that are easy to mix up: from QMK's and ZMK's lists of keycodes
NAMED = {"[": ("KC_LBRC", "&kp LBKT"), "]": ("KC_RBRC", "&kp RBKT"), "-": ("KC_MINS", "&kp MINUS"), "=": ("KC_EQL", "&kp EQUAL"),
         "\\": ("KC_BSLS", "&kp BSLH"), "/": ("KC_SLSH", "&kp FSLH"), ";": ("KC_SCLN", "&kp SEMI"), "'": ("KC_QUOT", "&kp SQT"),
         ",": ("KC_COMM", "&kp COMMA"), ".": ("KC_DOT", "&kp DOT"), "`": ("KC_GRV", "&kp GRAVE"), "Bksp": ("KC_BSPC", "&kp BSPC"),
         "Del": ("KC_DEL", "&kp DEL"), "Mouse1": ("MS_BTN1", "&mkp LCLK"), "Mouse2": ("MS_BTN2", "&mkp RCLK"),
         "Enter/@fn": ("LT(L_FN, KC_ENT)", "&lt L_FN RET"), "Mouse2/@fn": ("LT(L_FN, MS_BTN2)", "&mouse_lt L_FN RCLK"),
         "PgUp": ("KC_PGUP", "&kp PG_UP"), "PgDn": ("KC_PGDN", "&kp PG_DN"), "VolUp": ("KC_VOLU", "&kp C_VOL_UP"),
         "VolDown": ("KC_VOLD", "&kp C_VOL_DN"), "Next": ("KC_MNXT", "&kp C_NEXT"), "Prev": ("KC_MPRV", "&kp C_PREV")}


@pytest.mark.parametrize("name", NAMED)
def test_the_names_are_the_right_keys(name):
    assert (keycodes.qmk(name, ("fn",)), keycodes.zmk(name, ("fn",), ("Ptr",))) == NAMED[name]


@pytest.mark.parametrize("build, enter, right", [("wired", "KC_ENT", "MS_BTN2"), ("wireless", "&kp RET", "&mkp RCLK")])
def test_nothing_waits_for_a_layer_that_only_a_pointer_needs(build, enter, right):
    """Without one, Enter is sent when it goes down, and repeats."""
    d = design(f"{build} knob-ec11 keys-choc4")
    (keymap,) = (text for name, text in firmware.SOURCES[d.firmware](d).items() if name.endswith(("keymap.c", ".keymap")))
    assert re.search(rf"[\s,]{enter}[\s,]", keymap) and re.search(rf"[\s,]{right}[\s,]", keymap)
    assert "LT(" not in keymap and "&lt L_" not in keymap and "&mouse_lt L_" not in keymap


def test_turning_right_is_louder():
    wired, wireless = (firmware.SOURCES[design(b).firmware](design(b)) for b in ("wired", "wireless"))
    assert "{ ENCODER_CCW_CW(KC_VOLD, KC_VOLU), " in wired["keyboards/tuple58/wired/keymaps/default/keymap.c"]     # left, then right
    assert "<&inc_dec_kp C_VOL_UP C_VOL_DN>" in wireless["config/tuple58.keymap"]                                 # right, then left


def test_a_layer_can_leave_the_knobs_alone():
    d = design("wireless")
    bare = replace(d, keyboard=replace(d.keyboard, layers=tuple(replace(layer, knob=("___",) * 3) if layer.name == "system" else layer
                                                               for layer in d.keyboard.layers)))
    assert all(check.ok for check in compare(bare, firmware.SOURCES["zmk"](bare)))


def test_a_key_for_a_part_that_isnt_there_does_nothing():
    d = design("wired")
    assert common.lacks(d) == ("Rgb",) and common.lacks(design("wired-rgb")) == ()
    assert keycodes.qmk("RgbOn", (), common.lacks(d)) == "XXXXXXX" and keycodes.qmk("PtrFaster", (), common.lacks(d)) == "QK_KB_1"
    assert keycodes.zmk("PtrFaster", (), ("Ptr",)) == "&none" and keycodes.zmk("PtrFaster", ()) == "&tune 1"


@pytest.mark.parametrize("build", BUILDS)
def test_the_modules_can_be_the_other_way_round(build):
    """For somebody whose left hand points: the knob keeps what it does, and the half with the pointer still talks to the computer."""
    keyboard = load_keyboards()["tuple58"]
    lhs, rhs = (keyboard.builds[build].modules[side] for side in ("lhs", "rhs"))
    swapped = replace(keyboard, builds=keyboard.builds | {build: replace(keyboard.builds[build], modules={"lhs": rhs, "rhs": lhs})})
    d = resolve(swapped, build, load_plugins())
    files = firmware.SOURCES[d.firmware](d)
    assert [check.what for check in compare(d, files) if not check.ok] == []
    text = "".join(files.values())
    assert "{ ENCODER_CCW_CW(_______, _______), ENCODER_CCW_CW(KC_VOLD, KC_VOLU) }" in text or "sensors = <&encoder_rhs>" in text


def test_every_key_of_the_keymap_exists_and_is_there_once():
    d = design("wireless")
    known = [layer.name for layer in d.keyboard.layers]
    for layer in d.keyboard.layers:
        for name in common.names(d, layer):
            assert name.startswith("@") or name.split(keycodes.HELD)[0] in keycodes.NAMES
    base = [name for name in common.names(d, d.keyboard.layers[0]) if name not in ("___", "xxx")]
    assert len(base) == len(set(base)) == len(common.positions(d))
    with pytest.raises(ValueError, match="no key is called 'Any'"):
        keycodes.qmk("Any", known)
    with pytest.raises(ValueError, match="no layer 'games'"):
        keycodes.zmk("@games", known)
    with pytest.raises(ValueError, match="has 2 keys"):
        common.names(d, Layer("short", "A B"))


def test_no_pin_is_left_to_fill_in():
    for build in BUILDS:
        for name, text in firmware.SOURCES[design(build).firmware](design(build)).items():
            assert "$" not in text.replace("$(shields_list_contains", "").replace("${", ""), name

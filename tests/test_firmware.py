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
LINK, I2C, HAND, LEDS = "the halves can talk", "I2C is on the module's lines", "each half knows its side", "the LEDs are the board's"
NFC, WAKES, SLEEPS, ON_USB = ("the NFC pins are ordinary ones", "any key wakes a sleeping half", "a half that isn't used goes to sleep",
                              "one half talks to the computer")
SPI, SETTINGS = "SPI is on the module's lines", "what the parts need is switched on"


@cache
def design(build):
    return resolve(load_keyboards()["tuple58"], build, load_plugins())


def failed(build, change=lambda name, text: text):
    d = design(build)
    files = {name: change(name, text) for name, text in firmware.SOURCES[d.firmware](d).items()}
    return {check.what for check in compare(d, files) if not check.ok}


@pytest.mark.parametrize("build", BUILDS)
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
    ("wired", "config.h", "TX_PIN GP0", "TX_PIN GP1", LINK),
    ("wired", "config.h", "115200", "230400", LINK),
    ("wired", "config.h", "#define SERIAL_USART_FULL_DUPLEX\n", "", LINK),
    ("wired", "wired/rules.mk", "SERIAL_DRIVER = vendor\n", "", LINK),
    ("wired", "config.h", "GP3", "GP5", I2C),
    ("wired", "config.h", "POINTING_DEVICE_RIGHT", "POINTING_DEVICE_LEFT", POINTER),
    ("wired", "config.h", "#define SPLIT_POINTING_ENABLE\n", "", POINTER),
    ("wired", "config.h", "#define AZOTEQ_IQS5XX_ROTATION_180\n", "", POINTER),
    ("wired", "/wired.c", r"void keyboard_pre_init_kb.*?\n\}\n", "", POINTER),
    ("wired", "/wired.c", "GP27", "GP26", POINTER),
    ("wired", "/wired.c", r"gpio_set_pin_input_high\(GP27\)", "gpio_write_pin_low(GP27)", POINTER),
    ("wired", "/wired.c", r"if \(!is_keyboard", "if (is_keyboard", POINTER),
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
    ("wireless", "_lhs.overlay", "GPIO_PULL_UP", "GPIO_PULL_DOWN", KNOB),
    ("wireless", "_lhs.overlay", 'status = "okay"', 'status = "disabled"', KNOB),
    ("wireless", "tuple58.dtsi", "steps = <60>", "steps = <80>", KNOB),
    ("wireless", "tuple58.dtsi", "triggers-per-rotation = <30>", "triggers-per-rotation = <15>", KNOB),
    ("wireless", "_rhs.overlay", "flip-x;", "", POINTER),
    ("wireless", "_rhs.overlay", "rdy-gpios = <&gpio0 29", "rdy-gpios = <&gpio0 31", POINTER),
    ("wireless", "_rhs.overlay", "reset-gpios = <&gpio0 2 ", "reset-gpios = <&gpio0 31 ", POINTER),
    ("wireless", "_rhs.overlay", "GPIO_ACTIVE_LOW", "GPIO_ACTIVE_HIGH", POINTER),
    ("wireless", "_rhs.overlay", r"&pointer_rhs \{.*?\};", "", POINTER),
    ("wireless", "_lhs.overlay", r"&listener_rhs \{.*?\};", "", POINTER),
    ("wireless", "config/tuple58.conf", "CONFIG_ZMK_POINTING=y\n", "", POINTER),
    ("wireless", ".keymap", "&kp Q", "&kp W", KEYMAP),
    ("wireless", ".keymap", "C_VOL_UP C_VOL_DN", "C_VOL_DN C_VOL_UP", KEYMAP),
    ("wireless", "tuple58.dtsi", "nfct-pins-as-gpios;", "", NFC),
    ("wireless", "tuple58.dtsi", "wakeup-source;", "", WAKES),
    ("wireless", "config/tuple58.conf", "CONFIG_ZMK_SLEEP=y\n", "", SLEEPS),
    ("wireless", "Kconfig.defconfig", "if SHIELD_TUPLE58_LHS\n", "if SHIELD_TUPLE58_RHS\n", ON_USB),
    ("wired", "keymap.c", "L_BASE, L_FN,", "L_FN, L_BASE,", KEYMAP),
    ("wired", "keyboard.json", '"encoder": true', '"encoder": false', SETTINGS),
    ("wired", "keyboard.json", '"mousekey": true', '"mousekey": false', SETTINGS),
    ("wired", "keyboard.json", '"extrakey": true', '"extrakey": false', SETTINGS),
    ("wired", "keyboard.json", '"max_power": 500', '"max_power": 100', SETTINGS),
    ("wired", "default/rules.mk", "ENCODER_MAP_ENABLE = yes\n", "", SETTINGS),
    ("wired", "wired/rules.mk", "azoteq_iqs5xx", "pmw3360", SETTINGS),
    ("wired", "config.h", "#define AZOTEQ_IQS5XX_TPS43\n", "", SETTINGS),
    ("wired", "config.h", "HOLD_ENABLE true", "HOLD_ENABLE false", SETTINGS),
    ("wired", "/wired.c", r"void housekeeping_task_kb.*?\n\}\n", "", SETTINGS),
    ("wired", "/wired.c", r"wait_ms\(1\);", "", SETTINGS),
    ("wired", "/wired.c", "/ 90", "/ 1", SETTINGS),
    ("wired-rgb", "/wired_rgb.c", r"void keyboard_post_init_kb.*?\n\}\n", "", SETTINGS),
    ("wired-rgb", "keyboard.json", r'("ws2812": \{.*?"driver": )"vendor"', r'\1"bitbang"', SETTINGS),
    ("wired-rgb", "keyboard.json", '"val": 20', '"val": 255', LEDS),
    ("wired-rgb", "keyboard.json", '"rgb_matrix": true', '"rgb_matrix": false', LEDS),
    ("wireless", ".keymap", "#define L_FN 1\n#define L_SYSTEM 2", "#define L_FN 2\n#define L_SYSTEM 1", KEYMAP),
    ("wireless", "_rhs.overlay", "gpio1 11 GPIO_ACTIVE_HIGH", "gpio1 11 GPIO_ACTIVE_LOW", KEYS),
    ("wireless", "_lhs.conf", "CONFIG_EC11=y\n", "", SETTINGS),
    ("wireless", "_lhs.conf", "CONFIG_EC11_TRIGGER_GLOBAL_THREAD=y\n", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "sensors = <&encoder_lhs>", "sensors = <>", SETTINGS),
    ("wireless", "_rhs.overlay", "reg = <0x74>", "reg = <0x75>", SETTINGS),
    ("wireless", "_rhs.overlay", "one-finger-tap;", "", SETTINGS),
    ("wireless", "_rhs.overlay", "    scroll;", "", SETTINGS),
    ("wireless", "_rhs.overlay", r'(&pro_micro_i2c \{\s+status = )"okay"', r'\1"disabled"', SETTINGS),
    ("wireless", "config/tuple58.conf", "CONFIG_I2C=y\n", "", SETTINGS),
    ("wireless", "_lhs.overlay", r"input-processors = <&zip_scroll_scaler 1 3>;", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "zmk,physical-layout = &layout;", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "zmk,kscan = &kscan;", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "transform = <&transform>;", "", SETTINGS),
    ("wireless", "Kconfig.defconfig", r"config ZMK_SPLIT\n    default y", "config ZMK_SPLIT\n    default n", SETTINGS),
    ("wireless", "build.yaml", "tuple58_rhs", "tuple58_lhs", SETTINGS),
    ("wired-trackball", "config.h", "MOTION_PIN GP28", "MOTION_PIN GP27", POINTER),
    ("wired-trackball", "config.h", "RESET_PIN GP27", "RESET_PIN GP28", POINTER),
    ("wired-trackball", "config.h", "#define POINTING_DEVICE_ROTATION_180\n", "", POINTER),
    ("wired-trackball", "/wired_trackball.c", r"wait_ms\(10\);\s+gpio_set_pin_input_high", "gpio_set_pin_input", POINTER),
    ("wired-trackball", "config.h", "MISO_PIN GP4", "MISO_PIN GP7", SPI),
    ("wired-trackball", "config.h", "CS_PIN GP5", "CS_PIN GP3", SPI),
    ("wired-trackball", "/wired_trackball.c", "HALF_CLOCK 2", "HALF_CLOCK 1", SPI),
    ("wired-trackball", "/rules.mk", "custom", "pmw3360", SETTINGS),
    ("wired-trackball", "config.h", "#define MOUSE_EXTENDED_REPORT\n", "", SETTINGS),
    ("wired-trackball", "config.h", "#define POINTING_DEVICE_AUTO_MOUSE_ENABLE\n", "", SETTINGS),
    ("wired-trackball", "config.h", "DEFAULT_LAYER 1", "DEFAULT_LAYER 2", SETTINGS),
    ("wired-trackball", "/wired_trackball.c", r"set_auto_mouse_enable\(true\)", "set_auto_mouse_enable(false)", SETTINGS),
    ("wired-trackball", "/wired_trackball.c", r"layer_state_is\(2\)", "layer_state_is(3)", SETTINGS),
    ("wired-trackball", "/wired_trackball.c", r"report\.x - last_x", "report.x", SETTINGS),
    ("wired-trackball", "/wired_trackball.c", "    static int16_t x, y;", "    int16_t x = 0, y = 0;", SETTINGS),
    ("wired-trackball", "keymap.c", "MS_BTN3", "MS_BTN2", KEYMAP),
    ("wireless-trackball", "_rhs.overlay", "irq-gpios = <&gpio0 29", "irq-gpios = <&gpio0 2", POINTER),
    ("wireless-trackball", "_rhs.overlay", r"gpios = <2 \(", "gpios = <29 (", POINTER),
    ("wireless-trackball", "_rhs.overlay", r"gpios = <2 \(GPIO_ACTIVE_HIGH \| GPIO_PULL_UP\)", "gpios = <2 (GPIO_ACTIVE_HIGH)", POINTER),
    ("wireless-trackball", "_rhs.overlay", "gpio-hog;", "", POINTER),
    ("wireless-trackball", "_rhs.overlay", "invert-y;", "", POINTER),
    ("wireless-trackball", "_rhs.overlay", r"SPIM_MISO, 0, 22", "SPIM_MISO, 0, 11", SPI),
    ("wireless-trackball", "_rhs.overlay", r"(trackball_sleep \{.*?)SPIM_SCK, 1, 0", r"\1SPIM_SCK, 0, 6", SPI),
    ("wireless-trackball", "_rhs.overlay", "cs-gpios = <&gpio0 24", "cs-gpios = <&gpio0 22", SPI),
    ("wireless-trackball", "_rhs.overlay", "<500000>", "<2000000>", SPI),
    ("wireless-trackball", "_rhs.overlay", r'(&spi2 \{[^}]*status = )"okay"', r'\1"disabled"', SETTINGS),
    ("wireless-trackball", "_rhs.conf", "CONFIG_PMW3610_ALT=y\n", "", SETTINGS),
    ("wireless-trackball", "_rhs.conf", r"CONFIG_PMW3610_ALT_INIT\w+=300\n", "", SETTINGS),
    ("wireless-trackball", "_lhs.overlay", r"&zip_temp_layer 1 650", "&zip_temp_layer 2 650", SETTINGS),
    ("wireless-trackball", "_lhs.overlay", "<26 27 28 31 32 33 24 36 47 48 49 50 56 57>", "<26 27 28 31 32 33>", SETTINGS),
    ("wireless-trackball", "_lhs.overlay", r"layers = <2>", "layers = <1>", SETTINGS),
    ("wireless-trackball", "_lhs.overlay", r"INPUT_TRANSFORM_Y_INVERT", "0", SETTINGS),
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
         "PgUp": ("KC_PGUP", "&kp PG_UP"), "PgDn": ("KC_PGDN", "&kp PG_DN"), "VolUp": ("KC_VOLU", "&kp C_VOL_UP"),
         "VolDown": ("KC_VOLD", "&kp C_VOL_DN"), "Next": ("KC_MNXT", "&kp C_NEXT"), "Prev": ("KC_MPRV", "&kp C_PREV")}


@pytest.mark.parametrize("name", NAMED)
def test_the_names_are_the_right_keys(name):
    assert (keycodes.qmk(name, (), rgb=False), keycodes.zmk(name, ())) == NAMED[name]


def test_turning_right_is_louder():
    wired, wireless = (firmware.SOURCES[design(b).firmware](design(b)) for b in ("wired", "wireless"))
    assert "{ ENCODER_CCW_CW(KC_VOLD, KC_VOLU), " in wired["keyboards/tuple58/wired/keymaps/default/keymap.c"]     # left, then right
    assert "<&inc_dec_kp C_VOL_UP C_VOL_DN>" in wireless["config/tuple58.keymap"]                                 # right, then left


def test_a_layer_can_leave_the_knobs_alone():
    d = design("wireless")
    bare = replace(d, keyboard=replace(d.keyboard, layers=tuple(replace(layer, knobs={}) if layer.name == "system" else layer
                                                               for layer in d.keyboard.layers)))
    assert all(check.ok for check in compare(bare, firmware.SOURCES["zmk"](bare)))


def test_only_a_build_with_the_trackball_has_its_layer():
    assert {build: [layer.name for layer in common.layers(design(build))] for build in BUILDS} == {
        build: ["base", *["mouse"] * build.endswith("trackball"), "fn", "system"] for build in BUILDS}


def test_a_fragment_that_needs_a_missing_layer_is_refused():
    d = design("wired-trackball")
    bare = replace(d, keyboard=replace(d.keyboard, layers=tuple(layer for layer in d.keyboard.layers if layer.name != "mouse")))
    with pytest.raises(ValueError, match=r"needs \$layer_mouse"):
        firmware.SOURCES["qmk"](bare)


def test_every_key_of_the_keymap_exists_and_is_there_once():
    d = design("wireless")
    known = [layer.name for layer in d.keyboard.layers]
    for layer in d.keyboard.layers:
        for name in common.names(d, layer):
            assert name.startswith("@") or name in keycodes.NAMES
    base = [name for name in common.names(d, d.keyboard.layers[0]) if name not in ("___", "xxx")]
    assert len(base) == len(set(base)) == len(common.positions(d))
    with pytest.raises(ValueError, match="no key is called 'Any'"):
        keycodes.qmk("Any", known, rgb=False)
    with pytest.raises(ValueError, match="no layer 'games'"):
        keycodes.zmk("@games", known)
    with pytest.raises(ValueError, match="has 2 keys"):
        common.names(d, Layer("short", "A B"))


def test_the_trackpad_is_reset_and_turned_on_the_rhs():
    wired, wireless = (firmware.SOURCES[design(b).firmware](design(b)) for b in ("wired", "wireless"))
    folder = "keyboards/tuple58/wired"
    assert "#define POINTING_DEVICE_RIGHT\n" in wired[f"{folder}/config.h"] and "IQS5XX_ROTATION_180" in wired[f"{folder}/config.h"]
    assert re.search(r"if \(!is_keyboard_left_impl\(\)\) \{\s+gpio_set_pin_output\(GP27\);", wired[f"{folder}/wired.c"])
    lhs, rhs = (wireless[f"boards/shields/tuple58/tuple58_{side}.overlay"] for side in ("lhs", "rhs"))
    assert "flip-x;" in rhs and "flip-y;" in rhs and "azoteq" not in lhs and "&listener_rhs" in lhs


def test_no_pin_is_left_to_fill_in():
    for build in BUILDS:
        for name, text in firmware.SOURCES[design(build).firmware](design(build)).items():
            assert "$" not in text.replace("$(shields_list_contains", ""), name

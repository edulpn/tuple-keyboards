"""The firmware's source files, and that the check against the half board finds a wrong one."""
import re
from dataclasses import replace
from functools import cache
from pathlib import Path

import pytest

from tuple_kb.build import firmware
from tuple_kb.build.firmware import common, keycodes, modules
from tuple_kb.core.firmware import Layer
from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.verify.firmware import compare

BUILDS = tuple(load_keyboards()["tuple58"].builds)
KEYS, KEYMAP, BAY = ("every key is on its switch's row and column", "every key and knob does what the keymap says",
                     "the port's lines are on their pins, and a pointer and a knob are heard")
TOLD_APART = "every module is told apart and run as its board is wired"
LINK, HAND, LEDS = "the halves can talk", "each half knows its side", "the LEDs are the board's"
NFC, WAKES, SLEEPS, ON_USB = ("the NFC pins are ordinary ones", "any key wakes a sleeping half", "a half that isn't used goes to sleep",
                              "the rhs talks to the computer")
TUNED, SETTINGS = "each pointer is set as its module says", "what the parts need is switched on"


MODULES = ("trackball-34", "trackpad-tps43", "knob-ec11", "knob-oled", "keys-choc4")


@cache
def design(build, lhs="", rhs=""):
    chosen = {side: module for side, module in (("lhs", lhs), ("rhs", rhs)) if module}
    keyboard, name = load_keyboards()["tuple58"].with_modules(build, chosen)
    return resolve(keyboard, name, load_plugins())


def failed(build, change=lambda name, text: text):
    d = design(build)
    files = {name: change(name, text) for name, text in firmware.SOURCES[d.firmware](d).items()}
    return {check.what for check in compare(d, files) if not check.ok}


@pytest.mark.parametrize("build", BUILDS)
def test_it_matches_the_half_board(build):
    assert failed(build) == set()


@pytest.mark.parametrize("build", ["wired", "wired-rgb", "wireless"])
def test_the_modules_change_nothing(build):
    """They can be swapped, so every build with the same controller and lights has the same firmware, to the letter."""
    one = design(build)
    files = firmware.SOURCES[one.firmware](one)
    for others in (design(f"{build}-trackball"), *(design(build, module, MODULES[i - 1]) for i, module in enumerate(MODULES))):
        assert firmware.SOURCES[others.firmware](others) == files


FAULTS = [                                      # build, file, what is there, what a mistake would make of it, the check that finds it
    ("wired", "config.h", "COLUMNS { GP20, GP9", "COLUMNS { GP9, GP20", KEYS),
    ("wired", "config.h", "ROWS { GP29, GP26", "ROWS { GP26, GP29", KEYS),
    ("wired", "config.h", "HALF_ROWS (.*)\n#define HALF_COLUMNS", r"HALF_COLUMNS \1\n#define HALF_ROWS", KEYS),
    ("wired", "keyboard.json", '"driver": "custom"', '"driver": "quadrature"', BAY),
    ("wired", "config.h", "NUM_ENCODERS_RIGHT 5", "NUM_ENCODERS_RIGHT 4", BAY),
    ("wired", "modules.c", r"\.knob = 2", ".knob = 4", TOLD_APART),
    ("wired", "keyboard.json", r'"enabled": true,(\s*"transport")', r'"enabled": false,\1', LINK),
    ("wired", "keyboard.json", r'("usb_detect": \{\s*"enabled": )true', r"\1false", LINK),
    ("wired", "keymap.c", r"KC_VOLD,(\s*)KC_VOLU", r"KC_VOLU,\1KC_VOLD", KEYMAP),
    ("wired", "config.h", "#define SPLIT_ACTIVITY_ENABLE\n", "", SETTINGS),
    ("wired", "config.h", "#define SPLIT_LAYER_STATE_ENABLE\n", "", SETTINGS),
    ("wired", "keyboard.json", '"bootmagic": false', '"bootmagic": true', SETTINGS),
    ("wireless", ".keymap", "<&mo>, <&mkp>", "<&mkp>, <&mo>", SETTINGS),
    ("wireless", ".keymap", r'&lt \{[^}]*\};', "", SETTINGS),
    ("wireless", ".keymap", "tapping-term-ms = <400>;", "tapping-term-ms = <400>;\n    quick-tap-ms = <200>;", SETTINGS),
    ("wireless", ".keymap", "tapping-term-ms = <400>", "tapping-term-ms = <200>", SETTINGS),
    ("wired", "keyboard.json", '"term_per_key": true', '"term_per_key": false', SETTINGS),
    ("wired", "wired.c", r"\? 400 :", "? 200 :", SETTINGS),
    ("wired", "wired.c", "!IS_MOUSE", "IS_MOUSE", SETTINGS),
    ("wireless", "_lhs.conf", "CONFIG_ZMK_INPUT_SPLIT_MSG_QUEUE_SIZE=128\n", "", SETTINGS),
    ("wireless", "Kconfig", r"(config TUPLE_MODULE\n[^\n]*\n    default )y", r"\1n", SETTINGS),
    ("wireless", "CMakeLists.txt", r"if\(CONFIG_TUPLE_MODULE\)", "if(CONFIG_TUPLE_MODULES)", SETTINGS),
    ("wireless", ".keymap", '"balanced"', '"tap-preferred"', SETTINGS),
    ("wireless", "_rhs.conf", "CONFIG_ZMK_SPLIT_BLE_CENTRAL_POSITION_QUEUE_SIZE=32\n", "", SETTINGS),
    ("wired", "keyboard.json", '"permissive_hold": true', '"permissive_hold": false', SETTINGS),
    ("wired-trackball", "config.h", "#define QUICK_TAP_TERM 0\n", "", SETTINGS),
    ("wired", "keyboard.json", '"watchdog": true', '"watchdog": false', SETTINGS),
    ("wired", "keyboard.json", '"nkro": true', '"nkro": false', SETTINGS),
    ("wired-rgb", "keyboard.json", '"sleep": true', '"sleep": false', SETTINGS),
    ("wireless", "build.yaml", "    snippet: [^\n]*\n", "", SETTINGS),
    ("wireless", "build.yaml", "nice_nano//zmk", "nice_nano", SETTINGS),
    ("wireless", "west.yml", "revision: [0-9a-f]+", "revision: main", SETTINGS),
    ("wireless", "build.yml", "yml@[0-9a-f]+", "yml@main", SETTINGS),
    ("wireless", "Kconfig.shield", "contains,tuple58_rhs", "contains,tuple85_rhs", SETTINGS),
    ("wireless", ".keymap", "tapping-term-ms = <200>", "tapping-term-ms = <2000>", SETTINGS),
    ("wireless", "tuple58.conf", "SLEEP_TIMEOUT=7200000", "SLEEP_TIMEOUT=72000", SETTINGS),
    ("wireless", "_rhs.overlay", "bias-pull-up;", "", SETTINGS),
    ("wireless", ".keymap", "decides = <&lt>", "decides = <&mouse_lt>", SETTINGS),
    ("wireless", ".keymap", "&pointer_lt L_SCROLL", "&lt L_SCROLL", KEYMAP),
    ("wireless", "build.yaml", "artifact-name: tuple58_wireless_rhs", "artifact-name: tuple58_wireless_lhs", SETTINGS),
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
    ("wired", "keymap.c", r"\(KC_BRID, KC_BRIU\)", "(_______, _______)", KEYMAP),
    ("wired-rgb", "keyboard.json", '"max_brightness": 20', '"max_brightness": 255', LEDS),
    ("wired-rgb", "keyboard.json", r'"max_brightness": 20,', "", LEDS),
    ("wired-rgb", "config.h", "DIMMED_BRIGHTNESS 12", "DIMMED_BRIGHTNESS 13", LEDS),
    ("wired-rgb", "config.h", "#define DIMMED_BRIGHTNESS 12\n", "", LEDS),
    ("wired-rgb", "/wired_rgb.c", "ours = to_tell\\(\\)", "ours = FULL", SETTINGS),
    ("wired-rgb", "/wired_rgb.c", "out = to_tell\\(\\)", "out = FULL", SETTINGS),
    ("wired-rgb", "/wired_rgb.c", "other_dims = theirs != FULL", "other_dims = false", SETTINGS),
    ("wired-rgb", "/wired_rgb.c", "bool other_dims = true", "bool other_dims = false", SETTINGS),
    ("wired-rgb", "bay.c", r"module \? module->dims_leds : ", "module && module->dims_leds && ", SETTINGS),
    ("wired-rgb", "config.h", "#define SPLIT_TRANSACTION_IDS_KB TUPLE_DIMS\n", "", SETTINGS),
    ("wired-rgb", "modules.c", r", \.dims_leds = true", "", TOLD_APART),
    ("wired-rgb", "keyboard.json", '"pin": "GP8"', '"pin": "GP7"', LEDS),
    ("wired-rgb", "keyboard.json", r'("split_count": \[\s*)29', r"\g<1>28", LEDS),
    ("wired-rgb", "keyboard.json", r'("rgb_matrix": \{.*?"layout": \[\s*\{\s*"matrix": \[\s*0,\s*)5', r"\g<1>0", LEDS),
    ("wireless", "_rhs.overlay", "&gpio1 11 ", "&gpio1 6 ", KEYS),
    ("wireless", "_rhs.overlay", "col-offset = <10>", "col-offset = <9>", KEYS),
    ("wireless", "_rhs.overlay", "GPIO_PULL_DOWN", "GPIO_PULL_UP", KEYS),
    ("wireless", "tuple58.dtsi", r"RC\(0,0\)", "RC(0,1)", KEYS),
    ("wireless", "_lhs.overlay", "= <&gpio0 29", "= <&gpio0 2", BAY),
    ("wireless", ".keymap", "tap-ms = <1>", "tap-ms = <24>", SETTINGS),
    ("wireless", ".keymap", "tuple,behavior-wheel", "zmk,behavior-input-two-axis", KEYMAP),
    ("wireless", "tuple58.conf", "QUEUE_MAX_MSGS=128", "QUEUE_MAX_MSGS=16", SETTINGS),
    ("wired", "keyboard.json", '"default": {[^}]*}', '"default": {}', SETTINGS),
    ("wireless", ".keymap", "&wheel 0>, <&wheel 1", "&wheel 1>, <&wheel 0", KEYMAP),
    ("wired", "keymap.c", "MS_WHLU, MS_WHLD", "MS_WHLD, MS_WHLU", KEYMAP),
    ("wireless", "_lhs.overlay", r'(&knob_lhs \{\s+status = )"okay"', r'\1"disabled"', BAY),
    ("wireless", "tuple58.dtsi", "triggers-per-rotation = <360>", "triggers-per-rotation = <30>", BAY),
    ("wireless", ".keymap", "&kp Q", "&kp W", KEYMAP),
    ("wireless", ".keymap", "C_VOL_UP C_VOL_DN", "C_VOL_DN C_VOL_UP", KEYMAP),
    ("wireless", "tuple58.dtsi", "nfct-pins-as-gpios;", "", NFC),
    ("wireless", "tuple58.dtsi", "wakeup-source;", "", WAKES),
    ("wireless", "config/tuple58.conf", "CONFIG_ZMK_SLEEP=y\n", "", SLEEPS),
    ("wireless", "Kconfig.defconfig", "if SHIELD_TUPLE58_RHS\n", "if SHIELD_TUPLE58_LHS\n", ON_USB),
    ("wired", "keymap.c", "L_BASE, L_FN,", "L_FN, L_BASE,", KEYMAP),
    ("wired", "keyboard.json", '"encoder": true', '"encoder": false', BAY),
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
    ("wireless", "tuple58.dtsi", "<&knob_lhs &slider_1_lhs", "<&slider_1_lhs &knob_lhs", BAY),
    ("wireless", "tuple58.dtsi", "zmk,physical-layout = &layout;", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "zmk,kscan = &kscan;", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "transform = <&transform>;", "", SETTINGS),
    ("wireless", "Kconfig.defconfig", r"config ZMK_SPLIT\n    default y", "config ZMK_SPLIT\n    default n", SETTINGS),
    ("wireless", "build.yaml", "tuple58_rhs", "tuple58_lhs", SETTINGS),
    ("wired", "config.h", "#define SPLIT_POINTING_ENABLE\n", "", BAY),
    ("wired", "config.h", "#define POINTING_DEVICE_COMBINED\n", "", BAY),
    ("wired", "config.h", "MODULE_LINES { GP28, GP27,", "MODULE_LINES { GP27, GP28,", BAY),
    ("wired", "config.h", "SCL_PIN GP3", "SCL_PIN GP5", BAY),
    ("wired", "wired/rules.mk", "DRIVER = custom", "DRIVER = pmw3360", BAY),
    ("wired", "wired/rules.mk", r"SRC \+= modules/core/use.c\n", "", BAY),
    ("wired", "modules.c", r"\.miso = STRAP_LOW, \.cs = STRAP_OPEN", ".miso = STRAP_HIGH, .cs = STRAP_OPEN", TOLD_APART),
    ("wired", "modules.c", "LINE_GPIO2, LINE_SCLK", "LINE_SCLK, LINE_GPIO2", TOLD_APART),
    ("wired", "modules.c", r"\.screen = 32", ".screen = 64", TOLD_APART),
    ("wireless", "modules.c", r"\n[^\n]*// knob-ec11", "", TOLD_APART),
    ("wireless", "_rhs.overlay", "first-key = <76>", "first-key = <75>", KEYS),
    ("wireless", "tuple58.dtsi", r"RC\(0,13\)", "RC(0,12)", KEYS),
    ("wired", "config.h", "EECONFIG_KB_DATA_SIZE 16", "EECONFIG_KB_DATA_SIZE 8", SETTINGS),
    ("wireless", ".keymap", "tuple,behavior-show", "tuple,behavior-shows", SETTINGS),
    ("wireless", "config/tuple58.conf", "CONFIG_ZMK_HID_INDICATORS=y\n", "", SETTINGS),
    ("wired", "modules.c", r"\.turn = 2", ".turn = 0", TUNED),
    ("wired", "modules.c", r"\[IQS5XX\]", "[IQS7XX]", TUNED),
    ("wired", "modules.c", r"\.taps = true", ".taps = false", TUNED),
    ("wired-trackball", "config.h", "GP4, GP5", "GP5, GP4", BAY),
    ("wired-trackball", "core/pmw3610.c", "HALF_CLOCK 2", "HALF_CLOCK 1", BAY),
    ("wired-trackball", "modules.c", r"scroll_layers = 1 << 1", "scroll_layers = 1 << 2", TUNED),
    ("wired-trackball", "modules.c", r"slow_layers = 1 << 2", "slow_layers = 0", TUNED),
    ("wired-trackball", "modules.c", r"\.cpi = 1600", ".cpi = 800", TUNED),
    ("wired-trackball", "modules.c", "on_battery = false", "on_battery = true", TUNED),
    ("wired-trackball", "config.h", "#define MOUSE_EXTENDED_REPORT\n", "", SETTINGS),
    ("wired-trackball", "keymap.c", "MS_BTN3", "MS_BTN2", KEYMAP),
    ("wired-trackball", "keymap.c", "QK_KB_1", "QK_KB_2", KEYMAP),
    ("wired", "wired/rules.mk", "I2C_DRIVER_REQUIRED = yes\n", "", SETTINGS),
    ("wireless", "_lhs.overlay", "device = <&bay>;", "", BAY),
    ("wireless", "_rhs.overlay", r"= <&gpio0 29 (GPIO_ACTIVE_HIGH>\s+, )<&gpio0 2 ", r"= <&gpio0 2 \1<&gpio0 29 ", BAY),
    ("wireless", "_rhs.overlay", "TWIM_SDA, 0, 17", "TWIM_SDA, 0, 20", BAY),
    ("wireless", "_rhs.overlay", "on-rhs;", "", BAY),
    ("wireless", "_rhs.overlay", r"listener: listener \{.*?\};", "", BAY),
    ("wireless", "config/tuple58.conf", "CONFIG_ZMK_POINTING=y\n", "", BAY),
    ("wireless", "modules.c", "on_battery = true", "on_battery = false", TUNED),
    ("wireless", "_rhs.overlay", r'(&i2c0 \{\s+status = )"okay"', r'\1"disabled"', SETTINGS),
    ("wireless", "config/tuple58.conf", r"CONFIG_I2C_NRFX_TRANSFER_TIMEOUT=10\n", "", SETTINGS),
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
         "Enter/@fn": ("LT(L_FN, KC_ENT)", "&pointer_lt L_FN RET"), "Mouse2/@fn": ("LT(L_FN, MS_BTN2)", "&pointer_mouse_lt L_FN RCLK"),
         "PgUp": ("KC_PGUP", "&kp PG_UP"), "PgDn": ("KC_PGDN", "&kp PG_DN"), "VolUp": ("KC_VOLU", "&kp C_VOL_UP"),
         "VolDown": ("KC_VOLD", "&kp C_VOL_DN"), "Next": ("KC_MNXT", "&kp C_NEXT"), "Prev": ("KC_MPRV", "&kp C_PREV")}


@pytest.mark.parametrize("name", NAMED)
def test_the_names_are_the_right_keys(name):
    assert (keycodes.qmk(name, ("fn",)), keycodes.zmk(name, ("fn",))) == NAMED[name]


def test_turning_right_is_louder():
    wired, wireless = (firmware.SOURCES[design(b).firmware](design(b)) for b in ("wired", "wireless"))
    keymap = wired["keyboards/tuple58/wired/keymaps/default/keymap.c"]
    assert "[L_BASE] = {\n        ENCODER_CCW_CW(KC_VOLD, KC_VOLU), " in keymap          # left, then right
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
    assert keycodes.zmk("PtrFaster", (), common.lacks(d)) == "&tune 1"


def test_every_key_of_the_keymap_exists_and_is_there_once():
    d = design("wireless")
    for layer in d.keyboard.layers:
        for name in common.names(d, layer):
            assert name.startswith("@") or name.split(keycodes.HELD)[0] in keycodes.NAMES
    base = [name for name in common.names(d, d.keyboard.layers[0])[:2 * len(d.keyboard.keys)] if name not in ("___", "xxx")]
    assert len(base) == len(set(base)) == 2 * len(d.keyboard.keys)


def test_every_module_has_keys_of_its_own_on_each_half():
    """So that they can do something else on the other half, and a module that is swapped finds its own again."""
    d = design("wired")
    places, own = common.positions(d), 2 * len(d.keyboard.keys)
    assert len({(place.side, place.row, place.col) for place in places}) == len(places)
    own_keys = 1 + sum(len(module.keys) + module.chip_keys for module in d.modules)
    assert [place.side for place in places[own:]] == ["lhs"] * own_keys + ["rhs"] * own_keys
    for side in ("lhs", "rhs"):
        assert common.first_key(d, side) == own + 1 + (0 if side == "lhs" else own_keys)
        above = max(place.y for place in places[own:] if place.side == side)
        assert all(place.y - place.h / 2 >= above + 0.4 for place in places[:own])


def test_two_modules_that_the_firmware_couldnt_tell_apart_are_refused():
    d = design("wired")
    ours = {module.id: module for module in d.modules}
    knob, ball, dial = ours["knob-ec11"], ours["trackball-34"], ours["dial-as5600"]
    for other, why in ((replace(ours["keys-choc4"], carrier=knob.carrier), "say that they are the same"),
                       (replace(ball, id="faster", pointer=replace(ball.pointer, speed=99)), "don't behave alike"),
                       (replace(ours["keys-choc4"], carrier=None), "no resistor"),
                       (replace(ball, encoder=ours["knob-ec11"].encoder), "a sensor and encoder"),
                       (replace(ours["trackpad-tps43"], screen=ours["knob-oled"].screen), "a sensor and screen"),
                       (replace(ball, keys=ours["keys-choc4"].keys), "a sensor and keys"),
                       (replace(ours["keys-choc4"], pointer=ball.pointer, keys=()), "a sensor and a resistor"),
                       (replace(dial, needs=replace(dial.needs, i2c=(0x37,))), "says 0x37, and the driver for what it has asks at 0x36"),
                       (replace(ours["sliders-4"], needs=dial.needs), "says 0x36, .* asks at 0x48"),
                       (replace(ours["screen-13"], needs=dial.needs), "says 0x36, .* asks at 0x3C"),
                       (replace(dial, chip_keys=3), "only a controller of its own")):
        known = replace(d, modules=(knob, ball, other))
        with pytest.raises(ValueError, match=why):
            modules.strapped(known) and modules.pointers(known)


def test_a_name_that_is_wrong_is_refused():
    d = design("wireless")
    known = [layer.name for layer in d.keyboard.layers]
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


def test_the_addresses_that_modules_are_asked_at_are_those_of_the_drivers():
    core = Path(modules.__file__).parent / "core"
    for file, address in {**modules.ADDRESSES, "sliders": modules.SLIDERS_AT, "screen": modules.SCREEN_AT}.items():
        text = (core / f"{file}.{'h' if file == 'own' else 'c'}").read_text()
        assert int(re.search(r"#define (?:OWN_)?ADDRESS (\w+)", text)[1], 16) == address, file

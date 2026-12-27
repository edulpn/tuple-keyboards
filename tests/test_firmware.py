"""The firmware's source files, and that the check against the half board finds a wrong one."""
import re
from dataclasses import replace
from functools import cache

import pytest

from tuple_kb.build import firmware
from tuple_kb.build.firmware import common, keycodes
from tuple_kb.core.cartridge.description import Knob, Sensor
from tuple_kb.core.firmware import Layer
from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.verify.firmware import compare

BUILDS = tuple(load_keyboards()["tuple58"].builds)
KEYS, KEYMAP, KEPT, LINES = ("every key is on its switch's row and column", "every key and knob does what the keymap says",
                             "a cartridge's keys are where its code counts them", "a cartridge's lines are the port's")
HEARD, BOARD = "every knob and pointer of a cartridge is heard", "each module's description is of its board"
LINK, I2C, HAND, LEDS = "the halves can talk", "I2C is on the port's lines", "each half knows its side", "the LEDs are the board's"
NFC, WAKES, SLEEPS, ON_USB = ("the NFC pins are ordinary ones", "any key wakes a sleeping half", "a half that isn't used goes to sleep",
                              "one half talks to the computer")
ONE_LINE, SETTINGS = "the shared data line isn't faster than simulated", "what the parts need is switched on"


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
    ("wired", "keyboard.json", r'("matrix": \[\s*4,\s*)1\b', r"\g<1>0", KEYS),
    ("wired", "keyboard.json", r'"matrix": \[\s*0,\s*6', '"matrix": [0, 7', KEPT),
    ("wired", "keyboard.json", r'"matrix": \[\s*9,\s*11', '"matrix": [9, 10', KEYS),
    ("wired", "keyboard.json", r'"enabled": true,(\s*"transport")', r'"enabled": false,\1', LINK),
    ("wired", "keyboard.json", r'("usb_detect": \{\s*"enabled": )true', r"\1false", LINK),
    ("wired", "config.h", "TX_PIN GP0", "TX_PIN GP1", LINK),
    ("wired", "config.h", "115200", "230400", LINK),
    ("wired", "config.h", "#define SERIAL_USART_FULL_DUPLEX\n", "", LINK),
    ("wired", "wired/rules.mk", "SERIAL_DRIVER = vendor\n", "", LINK),
    ("wired", "config.h", "SCL_PIN GP3", "SCL_PIN GP5", I2C),
    ("wired", "config.h", "GP28, GP27", "GP27, GP28", LINES),
    ("wired", "config.h", "GP28, GP27, GP6", "GP6, GP27, GP28", LINES),
    ("wired", "config.h", "GP7, GP4", "GP4, GP7", LINES),
    ("wired", "config.h", ", GP5 }", " }", LINES),
    ("wired", "keyboard.json", '"driver": "custom"', '"driver": "quadrature"', HEARD),
    ("wired", "keyboard.json", '"encoder": true', '"encoder": false', HEARD),
    ("wired", "config.h", "NUM_ENCODERS_RIGHT 3", "NUM_ENCODERS_RIGHT 1", HEARD),
    ("wired", "config.h", "#define SPLIT_POINTING_ENABLE\n", "", HEARD),
    ("wired", "config.h", "#define POINTING_DEVICE_COMBINED\n", "", HEARD),
    ("wired", "wired/rules.mk", "POINTING_DEVICE_ENABLE = yes\n", "", HEARD),
    ("wired", "wired/rules.mk", "POINTING_DEVICE_DRIVER = custom", "POINTING_DEVICE_DRIVER = pmw3360", HEARD),
    ("wired", "core/pmw3610.c", "HALF_CLOCK 2", "HALF_CLOCK 1", ONE_LINE),
    ("wired", "/wired.c", "GP16", "GP17", HAND),
    ("wired", "/wired.c", r"input_high\(GP16\)", "input(GP16)", HAND),
    ("wired", "/wired.c", "return gpio_read_pin", "return !gpio_read_pin", HAND),
    ("wired", "keymap.c", "KC_Q", "KC_W", KEYMAP),
    ("wired", "keymap.c", "MS_BTN3", "MS_BTN2", KEYMAP),
    ("wired", "keymap.c", r"CARTRIDGE(\s+\),)", r"_______\1", KEYMAP),
    ("wired", "keymap.c", r"\(CARTRIDGE, CARTRIDGE\)", "(CARTRIDGE, _______)", KEYMAP),
    ("wired", "keymap.c", "L_MOUSE, L_FN,", "L_FN, L_MOUSE,", KEYMAP),
    ("wired-rgb", "keyboard.json", '"max_brightness": 20', '"max_brightness": 255', LEDS),
    ("wired-rgb", "keyboard.json", r'"max_brightness": 20,', "", LEDS),
    ("wired-rgb", "keyboard.json", '"pin": "GP8"', '"pin": "GP7"', LEDS),
    ("wired-rgb", "keyboard.json", r'("split_count": \[\s*)29', r"\g<1>28", LEDS),
    ("wired-rgb", "keyboard.json", r'("rgb_matrix": \{.*?"layout": \[\s*\{\s*"matrix": \[\s*0,\s*)5', r"\g<1>0", LEDS),
    ("wired-rgb", "keyboard.json", '"val": 20', '"val": 255', LEDS),
    ("wired-rgb", "keyboard.json", '"rgb_matrix": true', '"rgb_matrix": false', LEDS),
    ("wireless", "_rhs.overlay", "&gpio1 11 ", "&gpio1 6 ", KEYS),
    ("wireless", "_rhs.overlay", "col-offset = <12>", "col-offset = <11>", KEYS),
    ("wireless", "_rhs.overlay", "gpio1 11 GPIO_ACTIVE_HIGH", "gpio1 11 GPIO_ACTIVE_LOW", KEYS),
    ("wireless", "tuple58.dtsi", r"RC\(0,0\)", "RC(0,1)", KEYS),
    ("wireless", "tuple58.dtsi", r"RC\(0,6\) ( *)RC\(0,7\)", r"RC(0,7) \1RC(0,6)", KEPT),
    ("wireless", ".keymap", "first-position = <58>", "first-position = <57>", KEPT),
    ("wireless", "_lhs.overlay", r"<&gpio0 29 GPIO_ACTIVE_HIGH>(\s*, )<&gpio0 2 GPIO_ACTIVE_HIGH>",
     r"<&gpio0 2 GPIO_ACTIVE_HIGH>\1<&gpio0 29 GPIO_ACTIVE_HIGH>", LINES),
    ("wireless", "_rhs.overlay", "&gpio0 24 ", "&gpio0 22 ", LINES),
    ("wireless", "_lhs.overlay", "NRF_SAADC_AIN5", "NRF_SAADC_AIN4", LINES),
    ("wireless", "_rhs.overlay", "<&adc 0>, <&adc 1>", "<&adc 1>, <&adc 0>", LINES),
    ("wireless", "_rhs.overlay", r"TWIM_SDA, 0, 17", "TWIM_SDA, 0, 20", I2C),
    ("wireless", "_lhs.overlay", r"(cartridge_bus_sleep \{.*?)TWIM_SCL, 0, 20", r"\1TWIM_SCL, 0, 24", I2C),
    ("wireless", "_rhs.overlay", r'&knob_rhs_2 \{\s+status = "okay"', '&knob_rhs_2 { status = "disabled"', HEARD),
    ("wireless", "_rhs.overlay", "&knob_rhs_1", "&knob_lhs_1", HEARD),
    ("wireless", "tuple58.dtsi", "sensors = <&knob_lhs_1 &knob_lhs_2", "sensors = <&knob_lhs_2 &knob_lhs_1", HEARD),
    ("wireless", "_rhs.overlay", r"&pointer_rhs \{.*?\};", "", HEARD),
    ("wireless", "_lhs.overlay", r"listener_rhs: listener_rhs \{.*?\};", "", HEARD),
    ("wireless", "_lhs.overlay", "&cart_pointer 1", "&cart_pointer 0", HEARD),
    ("wireless", "config/tuple58.conf", "CONFIG_ZMK_POINTING=y\n", "", HEARD),
    ("wireless", "core/pmw3610.c", "HALF_CLOCK 2", "HALF_CLOCK 1", ONE_LINE),
    ("wireless", "_rhs.overlay", "    turned;\n", "", HAND),
    ("wireless", ".keymap", "&kp Q", "&kp W", KEYMAP),
    ("wireless", ".keymap", r"<&cart_turn>, <&cart_turn>;", "<&cart_turn>;", KEYMAP),
    ("wireless", ".keymap", "#define L_FN 2\n#define L_SYSTEM 3", "#define L_FN 3\n#define L_SYSTEM 2", KEYMAP),
    ("wireless", "tuple58.dtsi", "nfct-pins-as-gpios;", "", NFC),
    ("wireless", "tuple58.dtsi", "wakeup-source;", "", WAKES),
    ("wireless", "config/tuple58.conf", "CONFIG_ZMK_SLEEP=y\n", "", SLEEPS),
    ("wireless", "Kconfig.defconfig", "if SHIELD_TUPLE58_LHS\n", "if SHIELD_TUPLE58_RHS\n", ON_USB),
    ("wired", "keyboard.json", '"mousekey": true', '"mousekey": false', SETTINGS),
    ("wired", "keyboard.json", '"extrakey": true', '"extrakey": false', SETTINGS),
    ("wired", "keyboard.json", '"max_power": 500', '"max_power": 100', SETTINGS),
    ("wired", "keyboard.json", '"custom_lite": true', '"custom_lite": false', SETTINGS),
    ("wired", "default/rules.mk", "ENCODER_MAP_ENABLE = yes\n", "", SETTINGS),
    ("wired", "wired/rules.mk", "I2C_DRIVER_REQUIRED = yes\n", "", SETTINGS),
    ("wired", "wired/rules.mk", "ANALOG_DRIVER_REQUIRED = yes\n", "", SETTINGS),
    ("wired", "wired/rules.mk", "VIRTSER_ENABLE = yes\n", "", SETTINGS),
    ("wired", "config.h", "#define SPLIT_TRANSACTION_IDS_KB CARTRIDGE_DESCRIPTION\n", "", SETTINGS),
    ("wired", "config.h", "#define MOUSE_EXTENDED_REPORT\n", "", SETTINGS),
    ("wired", "config.h", "#define POINTING_DEVICE_AUTO_MOUSE_ENABLE\n", "", SETTINGS),
    ("wired", "config.h", "DEFAULT_LAYER 1", "DEFAULT_LAYER 2", SETTINGS),
    ("wired", "config.h", "AUTO_MOUSE_DELAY 200", "AUTO_MOUSE_DELAY 0", SETTINGS),
    ("wired", "qmk/half.c", r"cartridge_init\(!is_keyboard_left\(\)\)", "cartridge_init(false)", SETTINGS),
    ("wired", "qmk/pointing.c", r"set_auto_mouse_enable\(true\)", "set_auto_mouse_enable(false)", SETTINGS),
    ("wired-rgb", "/wired_rgb.c", r"void keyboard_post_init_kb.*?\n\}\n", "", SETTINGS),
    ("wired-rgb", "keyboard.json", r'("ws2812": \{.*?"driver": )"vendor"', r'\1"bitbang"', SETTINGS),
    ("wireless", "tuple58.dtsi", "zmk,physical-layout = &layout;", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "zmk,kscan = &half;", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "transform = <&transform>;", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "triggers-per-rotation = <360>", "triggers-per-rotation = <30>", SETTINGS),
    ("wireless", "tuple58.dtsi", r"cart_ask: cart_ask \{.*?\};", "", SETTINGS),
    ("wireless", "tuple58.dtsi", r"(    split_inputs \{)", r'\1 another: another@1 { compatible = "zmk,input-split"; };', SETTINGS),
    ("wireless", "_rhs.overlay", r'(&i2c0 \{\s+status = )"okay"', r'\1"disabled"', SETTINGS),
    ("wireless", "_rhs.conf", r"CONFIG_I2C_NRFX_TRANSFER_TIMEOUT=\d+\n", "", SETTINGS),
    ("wireless", "_rhs.conf", "CONFIG_ZMK_KSCAN_EVENT_QUEUE_SIZE=64", "CONFIG_ZMK_KSCAN_EVENT_QUEUE_SIZE=4", SETTINGS),
    ("wireless", "tuple58.dtsi", "tuple,cartridge-serial = &cartridge_serial;", "", SETTINGS),
    ("wireless", "tuple58.dtsi", "&zephyr_udc0 {", "&no_usb {", SETTINGS),
    ("wireless", "Kconfig", "    select USB_DEVICE_STACK\n", "", SETTINGS),
    ("wireless", "_lhs.overlay", "<24 26 27", "<26 27", SETTINGS),
    ("wireless", "_lhs.overlay", "    require-prior-idle-ms = <200>;\n", "", SETTINGS),
    ("wireless", ".keymap", "uses = <&kp &mkp &mo>", "uses = <&kp &mo &mkp>", SETTINGS),
    ("wireless", "zmk/half.c", r"cartridge_init\(ON_RHS\)", "cartridge_init(false)", SETTINGS),
    ("wireless", "Kconfig.defconfig", r"config ZMK_SPLIT\n    default y", "config ZMK_SPLIT\n    default n", SETTINGS),
    ("wireless", "build.yaml", "tuple58_rhs", "tuple58_lhs", SETTINGS),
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


WRONG = [                                       # the build, the module, what its description would say instead, and what is said about it
    ("wired", "knob-ec11", {"button": False}, "no push button"),
    ("wired", "knob-ec11", {"knobs": (Knob(("GPIO2", "GPIO1"), 15, 30),)}, "A, B and changes per click are"),
    ("wired", "knob-ec11", {"knobs": (Knob(("GPIO1", "GPIO2"), 24, 24),)}, "A, B and changes per click are"),
    ("wired", "knob-ec11", {"knobs": (Knob(("GPIO1", "CS"), 15, 30),)}, "it uses module-cs, which its board doesn't"),
    ("wired", "trackpad-tps43", {"sensor": Sensor("pmw3610")}, "its sensor is pmw3610, the board has iqs5xx"),
    ("wireless-trackball", "trackball-34", {"sensor": None}, "its sensor is not there, the board has pmw3610"),
    ("wireless-trackball", "trackball-34", {"button": True}, "a push button"),
]


@pytest.mark.parametrize("build, module, says, found", WRONG)
def test_a_description_of_another_board_is_found(build, module, says, found):
    d = design(build)
    halves = {side: replace(half, modules={bay: replace(one, cartridge=replace(one.cartridge, **says)) if one.id == module else one
                                           for bay, one in half.modules.items()}) for side, half in d.halves.items()}
    (check,) = (check for check in compare(replace(d, halves=halves), firmware.SOURCES[d.firmware](d)) if not check.ok)
    assert check.what == BOARD and f"{module}: {found}" in check.found


def test_turning_right_is_louder():
    """A knob's second effect is that of turning right."""
    (knob,) = (module.cartridge for module in design("wired").halves["lhs"].modules.values())
    assert knob.layers["base"] == ("Mute", "VolDown", "VolUp")


@pytest.mark.parametrize("build", ["wired", "wired-rgb", "wireless"])
def test_the_firmware_is_the_same_for_every_module(build):
    """Its name aside, which QMK has in the folder's."""
    def sources(name):
        d = design(name)
        return {file.replace(name.replace("-", "_"), "*"): text.replace(name, "*")
                for file, text in firmware.SOURCES[d.firmware](d).items()}
    assert sources(build) == sources(f"{build}-trackball")


def test_the_layers_that_cartridges_count_on_come_first():
    d = design("wireless")
    swapped = replace(d, keyboard=replace(d.keyboard, layers=d.keyboard.layers[::-1]))
    with pytest.raises(ValueError, match="its first layers have to be base, mouse, fn, system"):
        common.layers(swapped)


def test_a_fragment_that_needs_a_missing_signal_is_refused():
    with pytest.raises(ValueError, match=r"needs \$gpio9"):
        common.filled({"PIN": "$gpio9"}, {"gpio1": "GP28"})


def test_every_key_of_the_keymap_exists_and_is_there_once():
    d = design("wireless")
    known = [layer.name for layer in d.keyboard.layers]
    for layer in d.keyboard.layers:
        for name in common.names(d, layer):
            assert name.startswith("@") or name in keycodes.NAMES
    base = [name for name in common.names(d, d.keyboard.layers[0]) if name not in ("___", "xxx")]
    assert len(base) == len(set(base) - {keycodes.CARTRIDGE}) + 2 * common.POSITIONS == len(common.positions(d))
    with pytest.raises(ValueError, match="no key is called 'Any'"):
        keycodes.qmk("Any", known, rgb=False)
    with pytest.raises(ValueError, match="no layer 'games'"):
        keycodes.zmk("@games", known)
    with pytest.raises(ValueError, match="has 2 keys"):
        common.names(d, Layer("short", "A B"))


def test_no_pin_is_left_to_fill_in():
    for build in BUILDS:
        for name, text in firmware.SOURCES[design(build).firmware](design(build)).items():
            assert not re.search(r"\$[a-z]", text), name

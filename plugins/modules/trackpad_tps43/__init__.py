from tuple_kb.core import parts, vik
from tuple_kb.core.board import Text, Wire
from tuple_kb.core.carrier import Carrier, OnBoard
from tuple_kb.core.firmware import Qmk, Zmk
from tuple_kb.core.plugin import Body, Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S
from tuple_kb.core.solids import Prism, rectangle

TRACK = 0.25                        # mm
W, H = 43.5, 40.5                   # mm, Azoteq's TPS43 at its largest: 43.30 x 40.30, +/- 0.2

# An adapter under the trackpad, which is stuck to the lid. The notch is at the back, before the module is turned for the rhs. Six
# bent wires join it to the trackpad's labelled pads, so its small cable connector stays unused. RDY is GPIO 1 and NRST is GPIO 2
CARRIER = Carrier(
    outline=(5.0, -16.0, 19.0, 7.0),
    parts={
        "trackpad": OnBoard("tps43-pads", 11.7, -14.4, {"RDY": S.GPIO1, "NRST": S.GPIO2, "GND": "GND", "VDDHI": "3V3",
                                                         "SCL": S.SCL, "SDA": S.SDA}, parts.TPS43),
        "connector": OnBoard("vik-module-below", 11.7, 0.0, {"GND": "GND", "3V3": "3V3", "SDA": S.SDA, "SCL": S.SCL,
                                                              "GPIO1": S.GPIO1, "GPIO2": S.GPIO2}, parts.VIK_CONNECTOR, turn=90),
        "pull-up-scl": OnBoard("0805-below", 14.7, -7.9, {"1": S.SCL, "2": "3V3"}, parts.PULL_UP, turn=90),
        "pull-up-sda": OnBoard("0805-below", 16.7, -7.9, {"1": S.SDA, "2": "3V3"}, parts.PULL_UP, turn=90),
        "capacitor": OnBoard("0805-below", 12.5, -7.9, {"1": "GND", "2": "3V3"}, parts.LED_CAPACITOR, turn=90),
    },
    wires=(
        Wire(S.GPIO1, TRACK, ("B", (9.66, 0.25), (8.4, 0.25), "F", (6.7, -1.45), (6.7, -14.4))),
        Wire(S.GPIO2, TRACK, ("B", (9.66, 1.25), (6.9, 1.25), (6.9, -12.6), (8.7, -14.4))),
        Wire(S.SCL, TRACK, ("B", (9.66, -1.25), (7.7, -1.25), (7.7, -8.6), (9.7, -10.6), (14.7, -10.6), (14.7, -14.4))),
        Wire(S.SCL, TRACK, ("B", (14.7, -8.9), (14.7, -10.6))),
        Wire(S.SDA, TRACK, ("B", (9.66, -1.75), (8.85, -1.75), (8.4, -2.2), "F", (16.7, -10.5), (16.7, -14.4))),
        Wire(S.SDA, TRACK, ("B", (16.7, -8.9), (16.7, -14.4))),
        Wire("3V3", TRACK, ("B", (9.66, -2.75), (10.6, -2.75), (10.6, -9.6), "F", (12.7, -11.7), (12.7, -14.4))),
        Wire("3V3", TRACK, ("B", (10.6, -5.95), (16.7, -5.95), (16.7, -6.9))),
        *(Wire("3V3", TRACK, ("B", (x, -5.95), (x, -6.9))) for x in (12.5, 14.7)),
        Wire("GND", TRACK, ("B", (9.66, -2.25), (11.2, -2.25), "F")),
        Wire("GND", TRACK, ("B", (12.5, -8.9), (11.3, -8.9), "F")),
    ),
    texts=(*(Text(name, (x, -12.4), face) for name, x in (("RDY", 6.9), ("SDA", 17.2)) for face in "FB"),
           Text("4k7", (15.7, -10.4), "B"), Text("100n", (12.0, -10.4), "B")),
    drawings=(vik.logo((12.0, 3.9), "F", 1.1),),
)

# The trackpad is stuck into a pocket that leaves 1 mm of lid over it, and the adapter hangs 1 mm under its highest part
OVERLAY, THICK = 1.0, 2.03 * 1.1
BODY = Body(
    # and a groove on top shows where it is, inside the pocket's edge, where the trackpad backs the thin lid
    lid_cut=(Prism(rectangle((W + 0.4, H + 0.4), 0.5), -5.0, -OVERLAY),
             Prism(rectangle((W - 2.0, H - 2.0), 3.0).difference(rectangle((W - 3.6, H - 3.6), 2.2)), -0.3, 1.0)),
    board=-OVERLAY - THICK - 1.0,
    fills=(Prism(rectangle((W, H)), -OVERLAY - THICK, -OVERLAY),),
)

PLUGIN = Plugin(
    id="trackpad-tps43",
    kind=Kind.MODULE,
    title="Azoteq TPS43 trackpad",
    firmware={
        "qmk": Qmk(
            rules={"POINTING_DEVICE_ENABLE": "yes", "POINTING_DEVICE_DRIVER": "azoteq_iqs5xx"},
            defines={"SPLIT_POINTING_ENABLE": "", "POINTING_DEVICE_$SIDE": "", "AZOTEQ_IQS5XX_TPS43": "",
                     "AZOTEQ_IQS5XX_PRESS_AND_HOLD_ENABLE": "true",
                     "I2C1_SDA_PIN": "$sda", "I2C1_SCL_PIN": "$scl"},
            # QMK's driver doesn't know the reset pin, which the RP2040 pulls low when it starts. And the turn is a setting in the
            # trackpad that the driver flips: without a reset, every restart of the half would flip it back
            setup="""
gpio_set_pin_output($gpio2);
gpio_write_pin_low($gpio2);
wait_ms(1);
gpio_set_pin_input_high($gpio2);
""",
            code="""
// QMK's driver only ever presses buttons. When the half with the trackpad is the one on USB, nothing lets go of them again: this does,
// before the next report.
void housekeeping_task_kb(void) {
    report_mouse_t report = pointing_device_get_report();
    report.buttons = 0;
    pointing_device_set_report(report);
}

// The driver scrolls by one notch per count of the trackpad, about 45 per mm: here it takes 2 mm.
static int8_t notches(int16_t *counts, int8_t more) {
    *counts += more;
    int8_t whole = *counts / 90;
    *counts -= whole * 90;
    return whole;
}

report_mouse_t pointing_device_task_kb(report_mouse_t report) {
    static int16_t across, along;
    report.h = notches(&across, report.h);
    report.v = notches(&along, report.v);
    return pointing_device_task_user(report);
}
""",
            turned={"AZOTEQ_IQS5XX_ROTATION_180": ""},          # the pointer and the scrolling; QMK's own rotation leaves out the latter
        ),
        "zmk": Zmk(
            {"CONFIG_ZMK_POINTING": "y", "CONFIG_I2C": "y"},
            half="""
&pro_micro_i2c {
    status = "okay";
    clock-frequency = <I2C_BITRATE_FAST>;

    trackpad: trackpad@74 {
        compatible = "azoteq,iqs5xx";
        reg = <0x74>;
        rdy-gpios = <$gpio1 GPIO_ACTIVE_HIGH>;
        reset-gpios = <$gpio2 GPIO_ACTIVE_LOW>;
        one-finger-tap;
        two-finger-tap;
        press-and-hold;
        scroll;
    };
};
""",
            turned="""
&trackpad {
    flip-x;
    flip-y;
};
""",
            # The driver scrolls by one notch per 32 counts, 0.7 mm: here it takes 2 mm. ZMK's smooth scrolling isn't on, as at this
            # commit it is too fast on a computer that doesn't ask for it
            listens="""
    input-processors = <&zip_scroll_scaler 1 3>;
""",
            includes=("zephyr/dt-bindings/i2c/i2c.h",),
            pointer="trackpad",
            source=("AYM1607", "zmk-driver-azoteq-iqs5xx", "27321f0232b50f0af31eb27ff97d539933467ea4"),
        ),
    },
    needs=Needs(signals=(S.SDA, S.SCL, S.GPIO1, S.GPIO2), current_ma={"3V3": 5.0}, i2c=(0x74,)),
    parts={"module-connector": parts.VIK_CONNECTOR},
    carrier=CARRIER,
    body=BODY,
    outline=((-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)),
    items=(parts.MODULE_CABLE, parts.Item("stiff bare wire, 0.5 to 0.8 mm thick, 15 mm", 6)),
)

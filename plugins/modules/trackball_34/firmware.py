"""What the trackball adds to the firmware: its sensor's driver for QMK, which has none, and how to use an existing one in ZMK.

Both do the same: the ball moves the pointer, and scrolls while `fn` is held. Once it moves, the keymap's `mouse` layer is on for
a moment, for the mouse buttons under the fingers.
"""
from tuple_kb.core import values
from tuple_kb.core.firmware import Qmk, Zmk

CPI = 800                                       # counts per inch of the ball's surface: about 3400 in one turn
STEP = 64                                       # counts per step of scrolling, 2 mm
FURTHEST = 2048                                 # counts between two reports: the fastest the sensor can follow, for 80 ms
MOUSE_MS = 650                                  # how long the mouse layer stays on after the ball stops
TYPING_MS = 200                                 # and how long after a key the ball can't switch it on

QMK = Qmk(
    rules={"POINTING_DEVICE_ENABLE": "yes", "POINTING_DEVICE_DRIVER": "custom"},
    defines={"SPLIT_POINTING_ENABLE": "", "POINTING_DEVICE_$SIDE": "", "MOUSE_EXTENDED_REPORT": "",
             "TRACKBALL_SCLK_PIN": "$sclk", "TRACKBALL_MOSI_PIN": "$mosi", "TRACKBALL_MISO_PIN": "$miso", "TRACKBALL_CS_PIN": "$module_cs",
             "TRACKBALL_MOTION_PIN": "$gpio1", "TRACKBALL_RESET_PIN": "$gpio2",
             "POINTING_DEVICE_AUTO_MOUSE_ENABLE": "", "AUTO_MOUSE_DEFAULT_LAYER": "$layer_mouse",
             "AUTO_MOUSE_TIME": str(MOUSE_MS), "AUTO_MOUSE_DELAY": str(TYPING_MS)},
    turned={"POINTING_DEVICE_ROTATION_180": ""},
    code="""
// The trackball's sensor, a PMW3610, sends and receives on one line. It is on MISO, and MOSI reaches it through a resistor, which
// takes a slower clock than QMK's SPI driver can make. So the pins are moved from here.
// The timer counts whole microseconds: waiting for 2 takes between 1 and 2.
#define HALF_CLOCK 2

static uint16_t trackball_cpi;

static void trackball_send(uint8_t byte) {
    for (uint8_t bit = 0x80; bit; bit >>= 1) {
        gpio_write_pin_low(TRACKBALL_SCLK_PIN);
        gpio_write_pin(TRACKBALL_MOSI_PIN, byte & bit);
        wait_us(HALF_CLOCK);
        gpio_write_pin_high(TRACKBALL_SCLK_PIN);
        wait_us(HALF_CLOCK);
    }
}

static void trackball_write(uint8_t address, uint8_t value) {
    gpio_write_pin_low(TRACKBALL_CS_PIN);
    wait_us(2);
    trackball_send(address | 0x80);
    trackball_send(value);
    wait_us(12);
    gpio_write_pin_high(TRACKBALL_CS_PIN);
    wait_us(32);
}

static void trackball_read(uint8_t address, uint8_t *into, uint8_t count) {
    gpio_write_pin_low(TRACKBALL_CS_PIN);
    wait_us(2);
    trackball_send(address);
    gpio_set_pin_input(TRACKBALL_MOSI_PIN);
    wait_us(6);
    while (count--) {
        uint8_t byte = 0;
        for (uint8_t i = 0; i < 8; i++) {
            gpio_write_pin_low(TRACKBALL_SCLK_PIN);
            wait_us(HALF_CLOCK);
            byte = byte << 1 | gpio_read_pin(TRACKBALL_MISO_PIN);
            gpio_write_pin_high(TRACKBALL_SCLK_PIN);
            wait_us(HALF_CLOCK);
        }
        *into++ = byte;
    }
    gpio_write_pin_high(TRACKBALL_CS_PIN);
    wait_us(2);
    gpio_set_pin_output(TRACKBALL_MOSI_PIN);
}

// The sensor only takes settings while its bus has a clock of its own, which it otherwise saves.
static void trackball_settings(bool open) {
    trackball_write(0x41, open ? 0xBA : 0xB5);
    wait_us(300);
}

void pointing_device_driver_set_cpi(uint16_t cpi) {
    uint8_t steps = MIN(MAX(cpi / 200, 1), 16);
    trackball_cpi = steps * 200;
    trackball_settings(true);
    trackball_write(0x7F, 0xFF);
    trackball_write(0x05, steps);
    trackball_write(0x7F, 0x00);
    trackball_settings(false);
}

uint16_t pointing_device_driver_get_cpi(void) {
    return trackball_cpi;
}

bool pointing_device_driver_init(void) {
    gpio_set_pin_output(TRACKBALL_CS_PIN);
    gpio_write_pin_high(TRACKBALL_CS_PIN);
    gpio_set_pin_output(TRACKBALL_SCLK_PIN);
    gpio_write_pin_high(TRACKBALL_SCLK_PIN);
    gpio_set_pin_output(TRACKBALL_MOSI_PIN);
    gpio_set_pin_input(TRACKBALL_MISO_PIN);
    gpio_set_pin_input_high(TRACKBALL_MOTION_PIN);

    gpio_set_pin_output(TRACKBALL_RESET_PIN);
    gpio_write_pin_low(TRACKBALL_RESET_PIN);
    wait_ms(10);
    gpio_set_pin_input_high(TRACKBALL_RESET_PIN);
    wait_ms(50);

    uint8_t found;
    trackball_read(0x00, &found, 1);
    if (found != 0x3E) {
        return false;
    }
    trackball_settings(true);
    trackball_write(0x2D, 0x00);
    wait_ms(10);
    trackball_read(0x2D, &found, 1);                // it tests itself
    for (uint8_t address = 0x02; address <= 0x05; address++) {
        uint8_t unused;
        trackball_read(address, &unused, 1);
    }
    trackball_write(0x11, 0x0D);                    // a look every 4 ms, and less often once the ball has been still for a while
    trackball_write(0x1B, 0x04);
    trackball_write(0x1C, 0x04);
    trackball_write(0x1D, 0x0F);
    pointing_device_driver_set_cpi(CPI_AT_START);
    return (found & 0x0F) == 0x0F;
}

// The link between the halves only carries the latest report, so movement in between would be lost. So this reports how far the ball
// has gone in all, and pointing_device_task_kb, on the half with USB, takes the difference.
report_mouse_t pointing_device_driver_get_report(report_mouse_t report) {
    static int16_t x, y;
    if (!gpio_read_pin(TRACKBALL_MOTION_PIN)) {
        uint8_t moved[4];
        trackball_read(0x12, moved, sizeof(moved));
        if (moved[0] & 0x80) {                      // two numbers of 12 bits, their upper four together in the last byte
            x += (int16_t)((moved[3] & 0xF0) << 8 | moved[1] << 4) >> 4;
            y += (int16_t)((moved[3] & 0x0F) << 12 | moved[2] << 4) >> 4;
        }
    }
    report.x = x;
    report.y = y;
    return report;
}

static int8_t trackball_steps(int16_t *counts, int16_t more) {
    *counts += more;
    int8_t whole = *counts / STEP;
    *counts -= whole * STEP;
    return whole;
}

report_mouse_t pointing_device_task_kb(report_mouse_t report) {
    static int16_t last_x, last_y, across, along;
    int16_t x = report.x - last_x, y = report.y - last_y;
    // a half that has just started counts from 0, 0 again, and no hand turns the ball this far between two reports
    if (!(last_x || last_y) || !(report.x || report.y) || MAX(abs(x), abs(y)) > FURTHEST) {
        x = y = 0;
    }
    last_x = report.x;
    last_y = report.y;
    if (layer_state_is($layer_fn)) {
        report.h = trackball_steps(&across, x);
        report.v = trackball_steps(&along, -y);
        x = y = 0;
    }
    report.x = x;
    report.y = y;
    return pointing_device_task_user(report);
}

void pointing_device_init_kb(void) {
    set_auto_mouse_enable(true);
}
""".replace("CPI_AT_START", str(CPI)).replace("STEP", str(STEP)).replace("FURTHEST", str(FURTHEST)),
)

ZMK = Zmk(
    {"CONFIG_ZMK_POINTING": "y"},
    own={"CONFIG_PMW3610_ALT": "y",
         "CONFIG_PMW3610_ALT_INIT_POWER_UP_EXTRA_DELAY_MS": "300"},     # the controller switches 3V3 on while it starts
    half=f"""
&pinctrl {{
    trackball_default: trackball_default {{
        group1 {{
            psels = <NRF_PSEL(SPIM_SCK, $sclk_port, $sclk_number)>,
                    <NRF_PSEL(SPIM_MOSI, $mosi_port, $mosi_number)>,
                    <NRF_PSEL(SPIM_MISO, $miso_port, $miso_number)>;
        }};
    }};
    trackball_sleep: trackball_sleep {{
        group1 {{
            psels = <NRF_PSEL(SPIM_SCK, $sclk_port, $sclk_number)>,
                    <NRF_PSEL(SPIM_MOSI, $mosi_port, $mosi_number)>,
                    <NRF_PSEL(SPIM_MISO, $miso_port, $miso_number)>;
            low-power-enable;
        }};
    }};
}};

// the driver resets the sensor over the bus, so its reset pin only has to stay high
&gpio$gpio2_port {{
    trackball-reset {{
        gpio-hog;
        gpios = <$gpio2_number (GPIO_ACTIVE_HIGH | GPIO_PULL_UP)>;
        input;
    }};
}};

&spi2 {{
    compatible = "nordic,nrf-spim";
    status = "okay";
    pinctrl-0 = <&trackball_default>;
    pinctrl-1 = <&trackball_sleep>;
    pinctrl-names = "default", "sleep";
    cs-gpios = <$module_cs GPIO_ACTIVE_LOW>;

    trackball: trackball@0 {{
        compatible = "pixart,pmw3610-alt";
        reg = <0>;
        spi-max-frequency = <{values.ONE_LINE_HZ}>;
        irq-gpios = <$gpio1 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>;
        cpi = <{CPI}>;
        evt-type = <INPUT_EV_REL>;
        x-input-code = <INPUT_REL_X>;
        y-input-code = <INPUT_REL_Y>;
    }};
}};
""",
    turned="""
&trackball {
    invert-x;
    invert-y;
};
""",
    listens=f"""
    input-processors = <&zip_temp_layer $layer_mouse {MOUSE_MS}>;

    scroll {{
        layers = <$layer_fn>;
        input-processors = <&zip_xy_to_scroll_mapper>, <&zip_scroll_transform INPUT_TRANSFORM_Y_INVERT>, <&zip_scroll_scaler 1 {STEP}>;
    }};
""",
    listener=f"""
&zip_temp_layer {{
    require-prior-idle-ms = <{TYPING_MS}>;
    excluded-positions = <$positions_mouse $positions_held>;       // any other key switches the layer off at once
}};
""",
    includes=("zephyr/dt-bindings/input/input-event-codes.h",),
    pointer="trackball",
    source=("badjeff", "zmk-pmw3610-driver", "44b4a76b74d293a93cec4ccb7e04cb8d29c10f93"),
)

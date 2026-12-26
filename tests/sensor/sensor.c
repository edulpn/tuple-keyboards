// A PMW3610 as its datasheet describes it, on pins that are only numbers, and a keyboard's two halves round it. It stops with a message
// when the driver does something that the sensor wouldn't put up with. Reads lines from stdin: `move x y` turns the ball,
// `look` has the half with the ball report, `send` the half on USB, `fn 0` or `fn 1`, `restart`. Prints what the computer gets.
#include <string.h>
#include "quantum.h"

bool           pointing_device_driver_init(void);
uint16_t       pointing_device_driver_get_cpi(void);
report_mouse_t pointing_device_driver_get_report(report_mouse_t report);
report_mouse_t pointing_device_task_kb(report_mouse_t report);
void           pointing_device_init_kb(void);

#define NEVER -1000000000LL

static long long now;                                   // ns, counting the shortest time that every wait can take
static bool      level[PINS], output[PINS], fn, sees_mouse_layer;
static uint8_t   registers[256];
static int       ball_x, ball_y;                        // moved since the sensor was last read
static int       bits, shifted, address, page, burst;   // of the transfer that is going on
static bool      sending, bit_out;
static long long clock_edge = NEVER, selected = NEVER, byte_end = NEVER, unlocked = NEVER, reset_low = NEVER, awake = NEVER, written = NEVER;

static void stop(const char *why) {
    printf("stopped: %s at %lld ns\n", why, now);
    exit(1);
}

static void at_least(long long since, long long ns, const char *what) {
    if (now - since < ns) stop(what);
}

static int clamped(int value) {
    return MIN(MAX(value, -2048), 2047);
}

static uint8_t read_register(int at) {
    static uint8_t latched[4];
    if (at == 0x02 || (at == 0x12 && burst == 0)) {
        int x = clamped(ball_x), y = clamped(ball_y);
        latched[0] = x || y ? 0x80 : 0;
        latched[1] = x & 0xFF;
        latched[2] = y & 0xFF;
        latched[3] = (x >> 4 & 0xF0) | (y >> 8 & 0x0F);
        ball_x -= x;
        ball_y -= y;
    }
    if (at >= 0x02 && at <= 0x05) return latched[at - 0x02];
    if (at == 0x12) return burst < 4 ? latched[burst++] : 0;
    return registers[page + at];
}

static void write_register(int at, uint8_t value) {
    if (at == 0x41) {
        unlocked = value == 0xBA ? now : NEVER;
        return;
    }
    if (unlocked == NEVER) stop("a setting without the clock for it");
    at_least(unlocked, 300000, "a setting before its clock runs");
    if (at == 0x7F) page = value == 0xFF ? 0x80 : 0;
    else registers[page + at] = at == 0x2D ? 0x0F : value;
}

static bool line(void) {                                // MOSI reaches it through a resistor, so the sensor wins
    return sending ? bit_out : output[TRACKBALL_MOSI_PIN] ? level[TRACKBALL_MOSI_PIN] : true;
}

static void clocked(bool high) {
    at_least(clock_edge, 1000, "half a clock is too short");
    clock_edge = now;
    if (level[TRACKBALL_CS_PIN]) return;
    if (!high) {
        if (bits == 8 && !(address & 0x80)) {
            at_least(byte_end, 4000, "reading before the sensor has the answer");
            sending = true;
        }
        if (sending) {
            if (bits % 8 == 0) shifted = read_register(address);
            bit_out = shifted >> (7 - bits % 8) & 1;
        }
        return;
    }
    if (bits == 0) at_least(selected, 120, "a clock too soon after the chip select");
    if (!sending) shifted = (shifted << 1 | line()) & 0xFF;
    bits++;
    if (bits == 8) {
        address  = shifted;
        byte_end = now;
    } else if (bits == 16 && address & 0x80) {
        write_register(address & 0x7F, shifted);
        written = now;
    }
}

static void select_chip(bool high) {
    if (high) {
        if (address & 0x80) at_least(clock_edge, 10000, "the chip select ends a write too soon");
        sending = false;
    } else {
        at_least(awake, 10000000, "talking to a sensor that is still starting");
        at_least(written, 30000, "too soon after a write");
        bits = burst = address = 0;
        selected = now;
        if (!level[TRACKBALL_SCLK_PIN]) stop("the clock has to rest high");
    }
}

static void reset(void) {
    memset(registers, 0, sizeof(registers));
    registers[0x00] = 0x3E;
    registers[0x85] = 6;
    page            = 0;
    unlocked        = NEVER;
    awake           = now;
}

void wait_us(uint32_t us) {
    now += us ? (us - 1) * 1000LL : 0;
}

static void change(int pin, bool high) {
    if (level[pin] == high) return;
    level[pin] = high;
    if (pin == TRACKBALL_SCLK_PIN) clocked(high);
    if (pin == TRACKBALL_CS_PIN) select_chip(high);
    if (pin == TRACKBALL_RESET_PIN) {
        if (!high) reset_low = now;
        else at_least(reset_low, 1000000, "the reset is too short");
        if (high) reset();
    }
}

void gpio_write_pin(int pin, bool high) {
    if (!output[pin]) stop("a pin that isn't an output yet");
    change(pin, high);
}

bool gpio_read_pin(int pin) {
    if (pin == TRACKBALL_MOTION_PIN) return !(ball_x || ball_y);
    return pin == TRACKBALL_MISO_PIN ? line() : level[pin];
}

void gpio_set_pin_output(int pin) {
    if (pin == TRACKBALL_MOSI_PIN && sending) stop("both ends drive the line");
    output[pin] = true;
}

void gpio_set_pin_input(int pin) {
    output[pin] = false;
}

void gpio_set_pin_input_high(int pin) {
    output[pin] = false;
    change(pin, true);
}

bool layer_state_is(int layer) {
    return fn && layer == FN_LAYER;
}

void set_auto_mouse_enable(bool on) {
    sees_mouse_layer = on;
}

report_mouse_t pointing_device_task_user(report_mouse_t report) {
    return report;
}

static void start(void) {
    memset(output, 0, sizeof(output));
    for (int pin = 0; pin < PINS; pin++) level[pin] = true;
    if (!pointing_device_driver_init()) stop("the driver doesn't find the sensor");
}

int main(void) {
    char           what[16];
    int            a, b;
    report_mouse_t link = {0}, started = {0};
    reset();
    start();
    pointing_device_init_kb();
    printf("cpi %d in the sensor %d, page %d, performance %d, mouse layer %d\n", pointing_device_driver_get_cpi(), registers[0x85] * 200, page,
           registers[0x11], sees_mouse_layer);
    while (scanf("%15s", what) == 1) {
        if (!strcmp(what, "move") && scanf("%d %d", &a, &b) == 2) {
            ball_x += a;
            ball_y += b;
        } else if (!strcmp(what, "look")) {
            link = pointing_device_driver_get_report((report_mouse_t){0});
            link.x -= started.x;
            link.y -= started.y;
        } else if (!strcmp(what, "send")) {
            report_mouse_t report = link;
#ifdef POINTING_DEVICE_ROTATION_180
            report.x = -report.x;
            report.y = -report.y;
#endif
            report = pointing_device_task_kb(report);
            printf("%d %d %d %d\n", report.x, report.y, report.h, report.v);
        } else if (!strcmp(what, "fn") && scanf("%d", &a) == 1) {
            fn = a;
        } else if (!strcmp(what, "restart")) {
            if (!pointing_device_driver_init()) stop("the driver doesn't find the sensor again");
            started = pointing_device_driver_get_report((report_mouse_t){0});       // its memory is new, so it counts from 0
        }
    }
    return 0;
}

// Two halves under QMK, from what each one last sent to what the computer gets: halves lhs|rhs, the one with the USB cable. That one has a
// simulated module, if the settings have one for it. One command per line on stdin:
//   look DX DY         the other half's pointer moves and tells the link       wheel H V     and scrolls, in parts of a step
//   send               the half with USB reports: X Y H V                      restart       the other half counts from 0 again
//   move X Y, pad ONE TWO FINGERS X Y        what happens to the module        layers BITS   that are on
//   run MS             QMK's loop goes round: says how far the pointer and the wheel went, and the buttons that it saw
//   suspend MS         the computer sleeps, and wakes. It says the same. `look` while it sleeps is `asleep DX DY`, before it
//   type KEYCODE       a key goes down       wait MS       hold BUTTONS   the other half's pointer has them down, and `buttons`
//   down KEYCODE, up KEYCODE     a key that is a layer while it is held. `up` is a tap, and says whether QMK may send it
//   button BUTTONS     keys have them down   link 0|1      again          the keyboard starts again, with what it has stored
#include <stdio.h>
#include <string.h>
#include "bench.h"
#include "core/pointer.h"
#include "core/tuning.h"
#include "i2c_master.h"
#include "quantum.h"

bool pointing_device_driver_init(void);
void housekeeping_task_kb(void);
void suspend_power_down_kb(void);
void suspend_wakeup_init_kb(void);
report_mouse_t pointing_device_driver_get_report(report_mouse_t report);
report_mouse_t pointing_device_task_combined_kb(report_mouse_t lhs, report_mouse_t rhs);
bool process_record_kb(uint16_t keycode, keyrecord_t *record);
bool pre_process_record_kb(uint16_t keycode, keyrecord_t *record);
void pointing_device_init_kb(void);

layer_state_t layer_state = 1;

// A key's column is what it does in the first layer. In the fourth, which scrolls, N is the right button
uint16_t keymap_key_to_keycode(uint8_t layer, keypos_t key) { return !layer ? key.col : layer == 3 && key.col == 0x11 ? 0xD2 : KC_TRANSPARENT; }

static bool linked = true, usb_on_lhs;
static report_mouse_t keys;
static uint32_t stored;

uint32_t eeconfig_read_kb(void) { return stored; }
void eeconfig_update_kb(uint32_t value) { stored = value; }
void pointing_device_init_user(void) {}
void housekeeping_task_user(void) {}
void suspend_power_down_user(void) {}
void suspend_wakeup_init_user(void) {}
bool is_keyboard_left(void) { return usb_on_lhs; }
bool is_transport_connected(void) { return linked; }
report_mouse_t mousekey_get_report(void) { return keys; }
bool process_record_user(uint16_t keycode, keyrecord_t *record) { return keycode && record; }
bool pre_process_record_user(uint16_t keycode, keyrecord_t *record) { return keycode && record; }

report_mouse_t pointing_device_task_combined_user(report_mouse_t lhs, report_mouse_t rhs) {
    return (report_mouse_t){lhs.buttons | rhs.buttons, lhs.x + rhs.x, lhs.y + rhs.y, lhs.v + rhs.v, lhs.h + rhs.h};
}

// What QMK has for pins and I2C, on the simulated module of the half with USB
static const pin_t pins[LINES] = POINTING_LINES;

static line_t line_of(pin_t pin) {
    for (int line = 0; line < LINES; line++)
        if (pins[line] == pin) return line;
    stop("a pin that isn't the module's");
    return LINES;
}

void gpio_set_pin_input(pin_t pin) { module_input(line_of(pin)); }
void gpio_set_pin_input_high(pin_t pin) { module_input_high(line_of(pin)); }

// QMK sets the level first and makes it an output then
static bool written[LINES];
void gpio_write_pin(pin_t pin, bool high) {
    line_t line = line_of(pin);
    written[line] = high;
    if (output[line]) module_write(line, high);
}
void gpio_set_pin_output(pin_t pin) { module_output(line_of(pin), written[line_of(pin)]); }
bool gpio_read_pin(pin_t pin) { return pin == I2C1_SDA_PIN || pin == I2C1_SCL_PIN || module_reads(line_of(pin)); }

static bool i2c_is_on;
void i2c_init(void) { i2c_is_on = true; }
void palSetLineMode(pin_t pin, int mode) { stop("a bus that nothing holds"); }

// The address is the 7 bits of the chip's, and one for the driver
static i2c_status_t status(uint8_t address, bool answered, uint16_t timeout) {
    if (timeout > 10) stop("the whole keyboard waits for a bus that hangs");
    return i2c_is_on && !(address & 1) && answered ? I2C_STATUS_SUCCESS : -1;
}
i2c_status_t i2c_transmit(uint8_t address, const uint8_t *data, uint16_t length, uint16_t timeout) {
    return status(address, module_i2c_write(address >> 1, data, length), timeout);
}
i2c_status_t i2c_transmit_and_receive(uint8_t address, const uint8_t *data, uint16_t length, uint8_t *into, uint16_t into_length,
                                      uint16_t timeout) {
    return status(address, module_i2c_read(address >> 1, data, length, into, into_length), timeout);
}

void wait_us(uint16_t us) { module_waits(us); }
uint32_t timer_read32(void) { return now / 1000000; }

static report_mouse_t on_the_link;

static void moves(pointer_t by) {
    on_the_link.x += by.x, on_the_link.y += by.y, on_the_link.h += by.h, on_the_link.v += by.v, on_the_link.buttons = by.buttons;
}

static report_mouse_t asks(void) {
    report_mouse_t own = pointing_device_driver_get_report((report_mouse_t){0});
    return usb_on_lhs ? pointing_device_task_combined_kb(own, on_the_link) : pointing_device_task_combined_kb(on_the_link, own);
}

static int went[4], seen;

static void adds(report_mouse_t report) {
    went[0] += report.x, went[1] += report.y, went[2] += report.h, went[3] += report.v;
    seen |= report.buttons;
}

static void run(int ms) {
    for (; ms > 0; ms--, now += 1000000) {
        adds(asks());
        housekeeping_task_kb();
    }
}

// QMK's `protocol_pre_task` stays in a loop then, in which only the link goes on. It leaves that in the middle of its own round, so what comes
// after it is done once before QMK hears that the computer woke.
static pointer_t meanwhile;

static void suspend(int ms) {
    for (; ms > 0; ms -= 17, now += 17000000) suspend_power_down_kb();
    moves(meanwhile);
    meanwhile = (pointer_t){0};
    adds(asks());
    housekeeping_task_kb();
    suspend_wakeup_init_kb();
}

static void says(void) {
    printf("%d %d %d %d %d\n", went[0], went[1], went[2], went[3], seen);
    memset(went, 0, sizeof(went));
    seen = 0;
}

static void type(uint16_t keycode) {
    keyrecord_t key = {.event = {.pressed = true, .is_key = true}, .tap = {.count = 1}};
    process_record_kb(keycode, &key);
    key.event.pressed = false;
    process_record_kb(keycode, &key);
}

// QMK decides between a tap and a layer when the key goes up, and only then sends what it does
static bool changes(uint16_t keycode, bool pressed) {
    keyrecord_t key = {.event = {.key = {.col = keycode}, .pressed = pressed, .is_key = true}};
    if (!pre_process_record_kb(keycode, &key) || pressed) return false;
    key.event.pressed = true, key.tap.count = 1;
    return process_record_kb(keycode, &key);
}

int main(int count, char **arguments) {
    static char what[16];
    int a, b, c, x, y;
    usb_on_lhs = count < 2 || strcmp(arguments[1], "rhs");
    if (pointing[!usb_on_lhs]) module_in(pointing[!usb_on_lhs]);
    pointing_device_driver_init();
    pointing_device_init_kb();
    while (scanf("%15s", what) == 1) {
        if (!strcmp(what, "look") && scanf("%d %d", &a, &b) == 2) moves((pointer_t){.x = a, .y = b});
        else if (!strcmp(what, "wheel") && scanf("%d %d", &a, &b) == 2) moves((pointer_t){.h = a, .v = b});
        else if (!strcmp(what, "hold") && scanf("%d", &a)) moves((pointer_t){.buttons = a});
        else if (!strcmp(what, "move") && scanf("%d %d", &a, &b) == 2) ball_moves(a, b);
        else if (!strcmp(what, "pad") && scanf("%d %d %d %d %d", &a, &b, &c, &x, &y) == 5) pad_says(a, b, c, x, y);
        else if (!strcmp(what, "run") && scanf("%d", &a)) run(a), says();
        else if (!strcmp(what, "suspend") && scanf("%d", &a)) suspend(a), says();
        else if (!strcmp(what, "asleep") && scanf("%d %d", &a, &b) == 2) meanwhile = (pointer_t){.x = a, .y = b};
        else if (!strcmp(what, "restart")) memset(&on_the_link, 0, sizeof(on_the_link));
        else if (!strcmp(what, "layers") && scanf("%d", &a)) layer_state = a;
        else if (!strcmp(what, "type") && scanf("%i", &a)) type(a);
        else if (!strcmp(what, "down") && scanf("%i", &a)) changes(a, true);
        else if (!strcmp(what, "up") && scanf("%i", &a)) printf("%d\n", changes(a, false));
        else if (!strcmp(what, "wait") && scanf("%d", &a)) now += a * 1000000LL;
        else if (!strcmp(what, "button") && scanf("%d", &a)) keys.buttons = a;
        else if (!strcmp(what, "link") && scanf("%d", &a)) linked = a;
        else if (!strcmp(what, "again")) memset(tuning, 0, sizeof(tuning)), pointing_device_init_kb();
        else if (!strcmp(what, "buttons")) printf("%d\n", asks().buttons);
        else if (!strcmp(what, "send")) {
            report_mouse_t report = asks();
            printf("%d %d %d %d\n", report.x, report.y, report.h, report.v);
        } else return 2;
    }
    return 0;
}

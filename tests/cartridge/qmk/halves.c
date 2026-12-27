// Two halves under QMK, from what the other one last sent to what the computer gets. One command per line on stdin:
//   look DX DY         the rhs's pointer moves and tells the link       send   the half with USB reports: X Y H V
//   restart            the rhs counts from 0 again                      fn 0|1
//   plug HEX           the rhs's cartridge, and `unplug`
//   press ROW COLUMN   prints the keycode of that key on the first layer, and `release` what QMK then asks for
//   turn KNOB 0|1      the same for a knob, turned left or right
//   type KEYCODE       a key goes down       wait MS       hold BUTTONS   the rhs's pointer has them down, and `buttons`
//   button BUTTONS     keys have them down       link 0|1
#include <stdio.h>
#include <string.h>
#include "core/description.h"
#include "core/pointer.h"
#include "core/port.h"
#include "quantum.h"

report_mouse_t pointing_device_driver_get_report(report_mouse_t report);
report_mouse_t pointing_device_task_combined_kb(report_mouse_t lhs, report_mouse_t rhs);
bool process_record_kb(uint16_t keycode, keyrecord_t *record);
uint16_t keycode_at_keymap_location(uint8_t layer, uint8_t row, uint8_t column);
uint16_t keycode_at_encodermap_location(uint8_t layer, uint8_t knob, bool clockwise);

static description_t description;
static bool plugged, fn, pressed, linked = true;
static report_mouse_t keys;
static uint32_t clock_ms;

const description_t *half_description(bool rhs) {
    return rhs && plugged ? &description : NULL;
}

bool layer_state_is(uint8_t layer) {
    return fn && layer == LAYER_FN;
}

bool matrix_is_on(uint8_t row, uint8_t column) {
    return pressed && row < MATRIX_ROWS && column < MATRIX_COLS;
}

uint16_t keycode_at_keymap_location_raw(uint8_t layer, uint8_t row, uint8_t column) {
    return layer < LAYERS && row < MATRIX_ROWS && column < MATRIX_COLS ? CARTRIDGE : KC_NO;
}

uint16_t keycode_at_encodermap_location_raw(uint8_t layer, uint8_t knob, bool clockwise) {
    return layer < LAYERS && knob < 2 * MAX_KNOBS ? CARTRIDGE : KC_NO;
}

bool is_keyboard_left(void) {
    return true;
}

bool is_transport_connected(void) {
    return linked;
}

report_mouse_t mousekey_get_report(void) {
    return keys;
}

bool process_record_user(uint16_t keycode, keyrecord_t *record) {
    return keycode && record;
}

report_mouse_t pointing_device_task_combined_user(report_mouse_t lhs, report_mouse_t rhs) {
    return lhs.x || lhs.y ? lhs : rhs;
}

// No line and no bus: the test moves the pointer itself
void port_release(line_t line) { (void)line; }
void port_input(line_t line) { (void)line; }
void port_input_high(line_t line) { (void)line; }
void port_output(line_t line, bool high) { (void)line, (void)high; }
void port_write(line_t line, bool high) { (void)line, (void)high; }
bool port_read(line_t line) { return line < LINES; }
int16_t port_analog(line_t line) { return line; }
bool port_i2c_write(uint8_t address, const uint8_t *data, uint8_t count) { return address && data && !count; }
bool port_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count) {
    return address && from && !from_count && into && !count;
}
void port_wait_us(uint16_t us) { (void)us; }
uint32_t port_now(void) { return clock_ms; }
uint32_t timer_read32(void) { return clock_ms; }
void port_say(const char *text) { fputs(text, stdout); }

static void plug(const char *hex) {
    static uint8_t bytes[DESCRIPTION_MAX];
    uint16_t length = strlen(hex) / 2;
    for (uint16_t i = 0; i < length; i++) sscanf(hex + 2 * i, "%2hhx", &bytes[i]);
    plugged = !description_parse(bytes, length, &description);
}

static void send(report_mouse_t on_the_link) {
    report_mouse_t none = {0}, report = pointing_device_task_combined_kb(none, on_the_link);
    printf("%d %d %d %d\n", report.x, report.y, report.h, report.v);
}

int main(void) {
    static char what[16], hex[2 * DESCRIPTION_MAX + 1];
    report_mouse_t on_the_link = {0};
    int a, b;
    while (scanf("%15s", what) == 1) {
        if (!strcmp(what, "look") && scanf("%d %d", &a, &b) == 2) {
            pointer.x += a;
            pointer.y += b;
            on_the_link = pointing_device_driver_get_report((report_mouse_t){0});
        } else if (!strcmp(what, "send")) send(on_the_link);
        else if (!strcmp(what, "restart")) memset(&pointer, 0, sizeof(pointer));
        else if (!strcmp(what, "fn") && scanf("%d", &a) == 1) fn = a;
        else if (!strcmp(what, "plug") && scanf("%2048s", hex) == 1) plug(hex);
        else if (!strcmp(what, "unplug")) plugged = false;
        else if ((!strcmp(what, "press") || !strcmp(what, "release")) && scanf("%d %d", &a, &b) == 2) {
            pressed = what[0] == 'p';
            printf("%d\n", keycode_at_keymap_location(0, a, b));
        } else if (!strcmp(what, "type") && scanf("%i", &a)) {
            keyrecord_t key = {{.pressed = true, .is_key = true}};
            process_record_kb(a, &key);
        } else if (!strcmp(what, "wait") && scanf("%d", &a)) clock_ms += a;
        else if (!strcmp(what, "hold") && scanf("%d", &a)) pointer.buttons = a, on_the_link = pointing_device_driver_get_report((report_mouse_t){0});
        else if (!strcmp(what, "button") && scanf("%d", &a)) keys.buttons = a;
        else if (!strcmp(what, "link") && scanf("%d", &a)) linked = a;
        else if (!strcmp(what, "buttons")) printf("%d\n", pointing_device_task_combined_kb((report_mouse_t){0}, on_the_link).buttons);
        else if (!strcmp(what, "turn") && scanf("%d %d", &a, &b) == 2) printf("%d\n", keycode_at_encodermap_location(0, a, b));
        else return 2;
    }
    return 0;
}

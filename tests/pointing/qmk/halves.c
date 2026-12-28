// Two halves under QMK, from what each one last sent to what the computer gets. The lhs has the USB cable. One command per line on stdin:
//   look DX DY         the rhs's pointer moves and tells the link       wheel H V     and scrolls, in parts of a step
//   send               the half with USB reports: X Y H V               restart       the rhs counts from 0 again
//   other DX DY        the lhs's own pointer moves                      layers BITS   that are on
//   type KEYCODE       a key goes down       wait MS       hold BUTTONS   the rhs's pointer has them down, and `buttons`
//   down KEYCODE, up KEYCODE     a key that is a layer while it is held. `up` is a tap, and says whether QMK may send it
//   button BUTTONS     keys have them down   link 0|1      again          the keyboard starts again, with what it has stored
#include <stdio.h>
#include <string.h>
#include "core/pointer.h"
#include "core/tuning.h"
#include "quantum.h"

report_mouse_t pointing_device_driver_get_report(report_mouse_t report);
report_mouse_t pointing_device_task_combined_kb(report_mouse_t lhs, report_mouse_t rhs);
bool process_record_kb(uint16_t keycode, keyrecord_t *record);
bool pre_process_record_kb(uint16_t keycode, keyrecord_t *record);
void pointing_device_init_kb(void);

uint32_t layer_state = 1;
static bool linked = true;
static report_mouse_t keys;
static uint32_t clock_ms, stored;

uint32_t eeconfig_read_kb(void) { return stored; }
void eeconfig_update_kb(uint32_t value) { stored = value; }
void pointing_device_init_user(void) {}
void housekeeping_task_user(void) {}
bool is_keyboard_left(void) { return true; }
bool is_transport_connected(void) { return linked; }
report_mouse_t mousekey_get_report(void) { return keys; }
bool process_record_user(uint16_t keycode, keyrecord_t *record) { return keycode && record; }
bool pre_process_record_user(uint16_t keycode, keyrecord_t *record) { return keycode && record; }

report_mouse_t pointing_device_task_combined_user(report_mouse_t lhs, report_mouse_t rhs) {
    return (report_mouse_t){lhs.buttons | rhs.buttons, lhs.x + rhs.x, lhs.y + rhs.y, lhs.v + rhs.v, lhs.h + rhs.h};
}

// No line and no bus: the test moves the pointers itself
void port_input(line_t line) { (void)line; }
void port_input_high(line_t line) { (void)line; }
void port_output(line_t line, bool high) { (void)line, (void)high; }
void port_write(line_t line, bool high) { (void)line, (void)high; }
bool port_read(line_t line) { return line < LINES; }
bool port_i2c_write(uint8_t address, const uint8_t *data, uint8_t count) { return address && data && !count; }
bool port_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count) {
    return address && from && !from_count && into && !count;
}
void port_wait_us(uint16_t us) { (void)us; }
uint32_t port_now(void) { return clock_ms; }
uint32_t timer_read32(void) { return clock_ms; }

static report_mouse_t own, on_the_link;

static void moves(report_mouse_t *report, pointer_t by) {
    pointer = (pointer_t){report->x + by.x, report->y + by.y, report->h + by.h, report->v + by.v, by.buttons};
    *report = pointing_device_driver_get_report((report_mouse_t){0});
}

static void type(uint16_t keycode) {
    keyrecord_t key = {.event = {.pressed = true, .is_key = true}, .tap = {.count = 1}};
    process_record_kb(keycode, &key);
    key.event.pressed = false;
    process_record_kb(keycode, &key);
}

// QMK decides between a tap and a layer when the key goes up, and only then sends what it does
static bool changes(uint16_t keycode, bool pressed) {
    keyrecord_t key = {.event = {.pressed = pressed, .is_key = true}};
    if (!pre_process_record_kb(keycode, &key) || pressed) return false;
    key.event.pressed = true, key.tap.count = 1;
    return process_record_kb(keycode, &key);
}

int main(void) {
    static char what[16];
    int a, b;
    while (scanf("%15s", what) == 1) {
        if (!strcmp(what, "look") && scanf("%d %d", &a, &b) == 2) moves(&on_the_link, (pointer_t){.x = a, .y = b});
        else if (!strcmp(what, "wheel") && scanf("%d %d", &a, &b) == 2) moves(&on_the_link, (pointer_t){.h = a, .v = b});
        else if (!strcmp(what, "hold") && scanf("%d", &a)) moves(&on_the_link, (pointer_t){.buttons = a});
        else if (!strcmp(what, "other") && scanf("%d %d", &a, &b) == 2) moves(&own, (pointer_t){.x = a, .y = b});
        else if (!strcmp(what, "restart")) memset(&on_the_link, 0, sizeof(on_the_link));
        else if (!strcmp(what, "layers") && scanf("%d", &a)) layer_state = a;
        else if (!strcmp(what, "type") && scanf("%i", &a)) type(a);
        else if (!strcmp(what, "down") && scanf("%i", &a)) changes(a, true);
        else if (!strcmp(what, "up") && scanf("%i", &a)) printf("%d\n", changes(a, false));
        else if (!strcmp(what, "wait") && scanf("%d", &a)) clock_ms += a;
        else if (!strcmp(what, "button") && scanf("%d", &a)) keys.buttons = a;
        else if (!strcmp(what, "link") && scanf("%d", &a)) linked = a;
        else if (!strcmp(what, "again")) memset(tuning, 0, sizeof(tuning)), pointing_device_init_kb();
        else if (!strcmp(what, "buttons")) printf("%d\n", pointing_device_task_combined_kb(own, on_the_link).buttons);
        else if (!strcmp(what, "send")) {
            report_mouse_t report = pointing_device_task_combined_kb(own, on_the_link);
            printf("%d %d %d %d\n", report.x, report.y, report.h, report.v);
        } else return 2;
    }
    return 0;
}

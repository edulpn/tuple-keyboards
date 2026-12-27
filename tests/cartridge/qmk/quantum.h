// Stands in for QMK while tests/test_cartridge.py runs cartridge/qmk/pointing.c and effects.c on the computer. The keycodes are QMK's.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>

#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define ARRAY_SIZE(array) (sizeof(array) / sizeof((array)[0]))
#define MATRIX_ROWS 10
#define MATRIX_COLS 12

enum { KC_NO, KC_TRNS, KC_MUTE = 0xA8, KC_VOLU, KC_VOLD, KC_MNXT, KC_MPRV, KC_MPLY = 0xAE, KC_BRIU = 0xBD, KC_BRID, MS_BTN1 = 0xD1 };
#define MO(layer) (0x5220 | (layer))
#define CARTRIDGE 0x7E00

typedef struct {
    uint8_t buttons;
    int16_t x, y;
    int8_t v, h;
} report_mouse_t;

bool layer_state_is(uint8_t layer);
bool matrix_is_on(uint8_t row, uint8_t column);
uint16_t keycode_at_keymap_location_raw(uint8_t layer, uint8_t row, uint8_t column);
uint16_t keycode_at_encodermap_location_raw(uint8_t layer, uint8_t knob, bool clockwise);
void set_auto_mouse_enable(bool enable);
void set_auto_mouse_timeout(uint16_t timeout);
void pointing_device_init_user(void);
report_mouse_t pointing_device_task_combined_user(report_mouse_t lhs, report_mouse_t rhs);

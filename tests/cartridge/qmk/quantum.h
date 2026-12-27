// Stands in for QMK while tests/test_cartridge.py runs some of cartridge/qmk on the computer. The keycodes are QMK's.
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

#define IS_BASIC_KEYCODE(code) ((code) >= 0x04 && (code) <= 0xA4)
#define IS_KEYEVENT(event) ((event).is_key)

typedef struct {
    struct {
        bool pressed, is_key;
    } event;
} keyrecord_t;

typedef uint8_t pin_t;

#define I2C1_SDA_PIN 2
#define I2C1_SCL_PIN 3
#define I2C1_SCL_PAL_MODE 1
#define CARTRIDGE_LINES {28, 27, 6, 7, 4, 5}

void gpio_set_pin_input(pin_t pin);
void gpio_set_pin_input_high(pin_t pin);
void gpio_set_pin_output(pin_t pin);
void gpio_write_pin(pin_t pin, bool high);
bool gpio_read_pin(pin_t pin);
void palSetLineMode(pin_t pin, int mode);
void wait_us(uint16_t us);
uint32_t timer_read32(void);
#define timer_elapsed32(since) (timer_read32() - (since))

typedef struct {
    uint8_t buttons;
    int16_t x, y;
    int8_t v, h;
} report_mouse_t;

bool process_record_user(uint16_t keycode, keyrecord_t *record);
bool layer_state_is(uint8_t layer);
bool matrix_is_on(uint8_t row, uint8_t column);
uint16_t keycode_at_keymap_location_raw(uint8_t layer, uint8_t row, uint8_t column);
uint16_t keycode_at_encodermap_location_raw(uint8_t layer, uint8_t knob, bool clockwise);
bool is_keyboard_left(void);
report_mouse_t mousekey_get_report(void);
report_mouse_t pointing_device_task_combined_user(report_mouse_t lhs, report_mouse_t rhs);

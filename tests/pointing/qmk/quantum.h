// Stands in for QMK while tests/test_pointing.py runs pointing/qmk on the computer. The keycodes are QMK's.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>

#define MAX(a, b) ((a) > (b) ? (a) : (b))

#define QK_KB_0 0x7E00
#define KC_TRANSPARENT 1
#define IS_MOUSEKEY_BUTTON(code) ((code) >= 0xD1 && (code) <= 0xD8)
#define IS_BASIC_KEYCODE(code) ((code) >= 0x04 && (code) <= 0xA4)
#define IS_QK_LAYER_TAP(code) ((code) >= 0x4000 && (code) <= 0x4FFF)
#define QK_LAYER_TAP_GET_TAP_KEYCODE(code) ((code) & 0xFF)
#define QK_LAYER_TAP_GET_LAYER(code) (((code) >> 8) & 0xF)
#define IS_KEYEVENT(event) ((event).is_key)

typedef struct {
    uint8_t col, row;
} keypos_t;
typedef struct {
    struct {
        keypos_t key;
        bool pressed, is_key;
    } event;
    struct {
        uint8_t count;
    } tap;
} keyrecord_t;

typedef uint8_t pin_t;

#define I2C1_SDA_PIN 2
#define I2C1_SCL_PIN 3
#define I2C1_SCL_PAL_MODE 1
#define POINTING_LINES {28, 27, 6, 7, 4, 5}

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

typedef uint32_t layer_state_t;
extern layer_state_t layer_state;
#define get_highest_layer(layers) (31 - __builtin_clz((layers) | 1))
uint16_t keymap_key_to_keycode(uint8_t layer, keypos_t key);

uint32_t eeconfig_read_kb(void);
void eeconfig_update_kb(uint32_t value);
void pointing_device_init_user(void);
void housekeeping_task_user(void);
void suspend_power_down_user(void);
void suspend_wakeup_init_user(void);
uint16_t get_quick_tap_term(uint16_t keycode, keyrecord_t *record);
bool process_record_user(uint16_t keycode, keyrecord_t *record);
bool pre_process_record_user(uint16_t keycode, keyrecord_t *record);
bool is_keyboard_left(void);
report_mouse_t mousekey_get_report(void);
report_mouse_t pointing_device_task_combined_user(report_mouse_t lhs, report_mouse_t rhs);

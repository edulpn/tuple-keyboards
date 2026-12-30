// Stands in for QMK while tests/test_modules.py runs modules/qmk on the computer. The keycodes are QMK's.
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
#define QK_MOMENTARY 0x5220
#define IS_QK_MOMENTARY(code) ((code) >= QK_MOMENTARY && (code) <= 0x523F)
#define QK_MOMENTARY_GET_LAYER(code) ((code) & 0x1F)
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
#define MODULE_LINES {28, 27, 6, 7, 4, 5}
#define HALF_ROWS {29, 26, 22, 23, 21}
#define HALF_COLUMNS {20, 9, 12, 13, 14, 15}
#define MATRIX_ROWS 10                      // MATRIX_COLS and MODULE_KEYS come from the generator, by way of the test
#define ARRAY_SIZE(of) (sizeof(of) / sizeof((of)[0]))
typedef uint16_t matrix_row_t;
matrix_row_t matrix_get_row(uint8_t row);

void gpio_write_pin_high(pin_t pin);
void gpio_write_pin_low(pin_t pin);

void gpio_set_pin_input(pin_t pin);
void gpio_set_pin_input_high(pin_t pin);
void gpio_set_pin_input_low(pin_t pin);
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

#define EECONFIG_KB_DATA_SIZE 16

typedef uint32_t layer_state_t;
layer_state_t layer_state_set_kb(layer_state_t state);
layer_state_t layer_state_set_user(layer_state_t state);
extern layer_state_t layer_state, default_layer_state;
typedef struct {
    bool caps_lock;
} led_t;
led_t host_keyboard_led_state(void);
uint32_t last_input_activity_elapsed(void);
#define get_highest_layer(layers) (31 - __builtin_clz((layers) | 1))
uint16_t keymap_key_to_keycode(uint8_t layer, keypos_t key);

uint32_t eeconfig_read_kb_datablock(void *data, uint32_t offset, uint32_t length);
uint32_t eeconfig_update_kb_datablock(const void *data, uint32_t offset, uint32_t length);
void pointing_device_init_user(void);
void housekeeping_task_user(void);
void suspend_power_down_user(void);
void suspend_wakeup_init_user(void);
uint16_t get_quick_tap_term(uint16_t keycode, keyrecord_t *record);
bool process_record_user(uint16_t keycode, keyrecord_t *record);
bool pre_process_record_user(uint16_t keycode, keyrecord_t *record);
bool is_keyboard_left(void);
bool is_keyboard_master(void);
void matrix_power_up(void);
void matrix_power_down(void);
report_mouse_t mousekey_get_report(void);
report_mouse_t pointing_device_task_combined_user(report_mouse_t lhs, report_mouse_t rhs);

// Stands in for QMK while tests/test_trackball.py runs the trackball's driver on the computer: pins and time are only numbers here.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "config.h"

#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))
enum { GP0, GP1, GP2, GP3, GP4, GP5, GP6, GP7, GP8, GP9, GP10, GP11, GP12, GP13, GP14, GP15, GP16, GP17, GP18, GP19, GP20, GP21, GP22,
       GP23, GP24, GP25, GP26, GP27, GP28, GP29, PINS };

typedef struct {
    int16_t x, y;
    int8_t  h, v;
    uint8_t buttons;
} report_mouse_t;

void wait_us(uint32_t us);
#define wait_ms(ms) wait_us((ms) * 1000)
void gpio_write_pin(int pin, bool high);
#define gpio_write_pin_low(pin) gpio_write_pin(pin, false)
#define gpio_write_pin_high(pin) gpio_write_pin(pin, true)
bool gpio_read_pin(int pin);
void gpio_set_pin_output(int pin);
void gpio_set_pin_input(int pin);
void gpio_set_pin_input_high(int pin);
bool layer_state_is(int layer);
void set_auto_mouse_enable(bool on);
report_mouse_t pointing_device_task_user(report_mouse_t report);

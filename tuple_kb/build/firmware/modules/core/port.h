// What the code in this folder needs from the firmware round it. QMK, ZMK and the tests each have their own.
#pragma once
#include <stdbool.h>
#include <stdint.h>

// The module port's lines besides I2C and the matrix.
typedef enum { LINE_GPIO1, LINE_GPIO2, LINE_SCLK, LINE_MOSI, LINE_MISO, LINE_CS, LINES, NO_LINE = LINES } line_t;

void port_input(line_t line);
void port_input_high(line_t line);          // held high by a pull-up
void port_input_low(line_t line);           // held low by a pull-down
void port_release(line_t line);             // nobody uses it, so it may be at any level without costing a battery anything
void port_output(line_t line, bool high);
void port_write(line_t line, bool high);    // only after port_output
bool port_read(line_t line);

// Both give up after a few milliseconds, also when the bus has no pull-ups, and then return false.
bool port_i2c_write(uint8_t address, const uint8_t *data, uint8_t count);
bool port_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count);

void port_wait_us(uint16_t us);             // at least so long
uint32_t port_now(void);                    // ms

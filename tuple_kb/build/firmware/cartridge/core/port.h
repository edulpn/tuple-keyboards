// What the code in this folder needs from the firmware round it. QMK, ZMK and the tests each have their own.
#pragma once
#include <stdbool.h>
#include <stdint.h>

// The module port's lines that belong to the cartridge alone. The numbers are the ones a description uses.
typedef enum { LINE_GPIO1, LINE_GPIO2, LINE_SCLK, LINE_MOSI, LINE_MISO, LINE_CS, LINES } line_t;

void port_release(line_t line);             // an input that disturbs nothing: how every line is without a cartridge
void port_input(line_t line);
void port_input_high(line_t line);          // held high by a pull-up
void port_output(line_t line, bool high);
void port_write(line_t line, bool high);    // only after port_output
bool port_read(line_t line);
int16_t port_analog(line_t line);           // GPIO1 and GPIO2: 0 to 1023, of the 3.3 V supply

// Both give up after a few milliseconds, also when the bus has no pull-ups, and then return false.
bool port_i2c_write(uint8_t address, const uint8_t *data, uint8_t count);
bool port_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count);

void port_wait_us(uint16_t us);             // at least so long
uint32_t port_now(void);                    // ms
void port_say(const char *text);            // to the computer, over the USB serial port

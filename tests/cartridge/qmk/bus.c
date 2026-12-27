// Runs cartridge/qmk/port.c on an I2C bus on which something holds SDA low for so many clocks, or SCL for good:
// bus <clocks> <whether SCL is held>. It says whether the driver was asked, the clocks, the microseconds, and whether SCL is the driver's again.
#include <stdio.h>
#include "i2c_master.h"
#include "quantum.h"
#include "../core/port.h"

static int held_for, clocks, us, asked;
static bool scl_held, scl_low, scl_is_the_drivers;

void i2c_init(void) {
    scl_is_the_drivers = true;
}

i2c_status_t i2c_transmit(uint8_t address, const uint8_t *data, uint16_t length, uint16_t timeout) {
    asked++;
    return I2C_STATUS_SUCCESS;
}

i2c_status_t i2c_transmit_and_receive(uint8_t address, const uint8_t *data, uint16_t length, uint8_t *into, uint16_t into_length,
                                      uint16_t timeout) {
    return i2c_transmit(address, data, length, timeout);
}

void palSetLineMode(pin_t pin, int mode) {
    if (pin == I2C1_SCL_PIN) scl_is_the_drivers = mode == I2C1_SCL_PAL_MODE;
}

void gpio_set_pin_output(pin_t pin) {
    if (pin != I2C1_SCL_PIN) exit(1);
    scl_is_the_drivers = false;
    scl_low = true;
}

void gpio_write_pin(pin_t pin, bool high) {
    if (high) exit(1);                  // the bus is never driven high
}

void gpio_set_pin_input_high(pin_t pin) {
    if (scl_low) clocks++;
    scl_low = false;
}

bool gpio_read_pin(pin_t pin) {
    return pin == I2C1_SDA_PIN ? clocks >= held_for : !scl_held && !scl_low;
}

void wait_us(uint16_t time) {
    us += time;
}

void gpio_set_pin_input(pin_t pin) {}

uint32_t timer_read32(void) {
    return 0;
}

int16_t analogReadPin(pin_t pin) {
    return 0;
}

int main(int count, char **given) {
    uint8_t byte = 0;
    held_for = atoi(given[1]);
    scl_held = atoi(given[2]);
    bool done = port_i2c_read(0x50, &byte, 1, &byte, 1);
    printf("%d %d %d %d %d\n", done, asked, clocks, us, scl_is_the_drivers);
}

// The module port's lines and buses, for the code in ../core.
#include "../core/port.h"
#include "analog.h"
#include "i2c_master.h"
#include "quantum.h"

#define GIVE_UP 5                       // ms

static const pin_t lines[LINES] = CARTRIDGE_LINES;

void port_release(line_t line) {
    gpio_set_pin_input(lines[line]);
}

void port_input(line_t line) {
    gpio_set_pin_input(lines[line]);
}

void port_input_high(line_t line) {
    gpio_set_pin_input_high(lines[line]);
}

void port_output(line_t line, bool high) {
    gpio_write_pin(lines[line], high);
    gpio_set_pin_output(lines[line]);
}

void port_write(line_t line, bool high) {
    gpio_write_pin(lines[line], high);
}

bool port_read(line_t line) {
    return gpio_read_pin(lines[line]);
}

int16_t port_analog(line_t line) {
    return analogReadPin(lines[line]);
}

bool port_i2c_write(uint8_t address, const uint8_t *data, uint8_t count) {
    i2c_init();
    return i2c_transmit(address << 1, data, count, GIVE_UP) == I2C_STATUS_SUCCESS;
}

bool port_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count) {
    i2c_init();
    return i2c_transmit_and_receive(address << 1, from, from_count, into, count, GIVE_UP) == I2C_STATUS_SUCCESS;
}

void port_wait_us(uint16_t us) {
    wait_us(us);
}

uint32_t port_now(void) {
    return timer_read32();
}

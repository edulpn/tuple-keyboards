// The module port's lines and buses, for the code in ../core.
#include "../core/port.h"
#include "analog.h"
#include "i2c_master.h"
#include "quantum.h"

#define GIVE_UP 5                       // ms
#define CLOCKS 9                        // a byte and its answer
#define HALF_CLOCK_US 5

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

static bool bus_rests(void) {
    return gpio_read_pin(I2C1_SDA_PIN) && gpio_read_pin(I2C1_SCL_PIN);
}

// A chip that was interrupted in the middle of a byte, by a restart of the controller, holds SDA low until it could send the rest.
static void free_bus(void) {
    for (uint8_t i = 0; i < CLOCKS && !gpio_read_pin(I2C1_SDA_PIN); i++) {
        gpio_write_pin(I2C1_SCL_PIN, false);
        gpio_set_pin_output(I2C1_SCL_PIN);
        wait_us(HALF_CLOCK_US);
        gpio_set_pin_input_high(I2C1_SCL_PIN);
        wait_us(HALF_CLOCK_US);
    }
    palSetLineMode(I2C1_SCL_PIN, I2C1_SCL_PAL_MODE);
}

// QMK switches the controller's own pull-ups on, so without a cartridge both lines are high. If something holds one low, this takes a tenth
// of a millisecond, and QMK's driver isn't left to wait for it.
static bool bus_is_ready(void) {
    i2c_init();
    if (!bus_rests()) free_bus();
    return bus_rests();
}

bool port_i2c_write(uint8_t address, const uint8_t *data, uint8_t count) {
    return bus_is_ready() && i2c_transmit(address << 1, data, count, GIVE_UP) == I2C_STATUS_SUCCESS;
}

bool port_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count) {
    return bus_is_ready() && i2c_transmit_and_receive(address << 1, from, from_count, into, count, GIVE_UP) == I2C_STATUS_SUCCESS;
}

void port_wait_us(uint16_t us) {
    wait_us(us);
}

uint32_t port_now(void) {
    return timer_read32();
}

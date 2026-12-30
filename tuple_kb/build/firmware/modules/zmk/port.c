// The module port's lines and buses, for the code in ../core.
#include "../core/port.h"
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/kernel.h>
#include "module.h"

static const struct gpio_dt_spec lines[] = {DT_FOREACH_PROP_ELEM_SEP(MODULE, line_gpios, GPIO_DT_SPEC_GET_BY_IDX, (, ))};
static const struct device *const bus = DEVICE_DT_GET(DT_PHANDLE(MODULE, i2c));

BUILD_ASSERT(ARRAY_SIZE(lines) == LINES);

static void configure(line_t line, gpio_flags_t flags) {
    gpio_pin_configure(lines[line].port, lines[line].pin, flags);
}

void port_input(line_t line) {
    configure(line, GPIO_INPUT);
}

void port_input_high(line_t line) {
    configure(line, GPIO_INPUT | GPIO_PULL_UP);
}

void port_input_low(line_t line) {
    configure(line, GPIO_INPUT | GPIO_PULL_DOWN);
}

void port_release(line_t line) {
    configure(line, GPIO_DISCONNECTED);
}

void port_output(line_t line, bool high) {
    configure(line, high ? GPIO_OUTPUT_HIGH : GPIO_OUTPUT_LOW);
}

void port_write(line_t line, bool high) {
    gpio_pin_set_raw(lines[line].port, lines[line].pin, high);
}

bool port_read(line_t line) {
    return gpio_pin_get_raw(lines[line].port, lines[line].pin) > 0;
}

bool port_i2c_write(uint8_t address, const uint8_t *data, uint8_t count) {
    return !i2c_write(bus, data, count, address);
}

bool port_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count) {
    return !i2c_write_read(bus, address, from, from_count, into, count);
}

void port_wait_us(uint16_t us) {
    k_busy_wait(us);
}

uint32_t port_now(void) {
    return k_uptime_get_32();
}

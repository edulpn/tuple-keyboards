// The module port's lines and buses, for the code in ../core.
#include "../core/port.h"
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/kernel.h>
#include "zmk.h"

static const struct gpio_dt_spec lines[] = {DT_FOREACH_PROP_ELEM_SEP(HALF, line_gpios, GPIO_DT_SPEC_GET_BY_IDX, (, ))};
static const struct device *const bus = DEVICE_DT_GET(DT_PHANDLE(HALF, i2c));

BUILD_ASSERT(ARRAY_SIZE(lines) == LINES);

static void configure(line_t line, gpio_flags_t flags) {
    gpio_pin_configure(lines[line].port, lines[line].pin, flags);
}

void port_release(line_t line) {
    configure(line, GPIO_DISCONNECTED);
}

void port_input(line_t line) {
    configure(line, GPIO_INPUT);
}

void port_input_high(line_t line) {
    configure(line, GPIO_INPUT | GPIO_PULL_UP);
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

#if DT_NODE_HAS_PROP(HALF, io_channels)
#include <zephyr/drivers/adc.h>

static const struct adc_dt_spec voltages[] = {ADC_DT_SPEC_GET_BY_IDX(HALF, 0), ADC_DT_SPEC_GET_BY_IDX(HALF, 1)};

int16_t port_analog(line_t line) {
    int16_t value = 0;
    struct adc_sequence sequence = {.buffer = &value, .buffer_size = sizeof(value)};
    adc_channel_setup_dt(&voltages[line]);
    adc_sequence_init_dt(&voltages[line], &sequence);
    adc_read(voltages[line].dev, &sequence);
    return MAX(value, 0);
}
#else
int16_t port_analog(line_t line) {
    return 0;
}
#endif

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

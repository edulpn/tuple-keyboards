// The port straight on the simulated module, for modules/core by itself.
#include "bench.h"

void port_input(line_t line) { module_input(line); }
void port_input_high(line_t line) { module_input_high(line); }
void port_input_low(line_t line) { module_input_low(line); }
void port_release(line_t line) { module_release(line); }
void port_output(line_t line, bool high) { module_output(line, high); }
void port_write(line_t line, bool high) { module_write(line, high); }
bool port_read(line_t line) { return module_reads(line); }
bool port_i2c_write(uint8_t address, const uint8_t *data, uint8_t count) { return module_i2c_write(address, data, count); }
bool port_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count) {
    return module_i2c_read(address, from, from_count, into, count);
}
void port_wait_us(uint16_t us) { module_waits(us); }
uint32_t port_now(void) { return now / 1000000; }

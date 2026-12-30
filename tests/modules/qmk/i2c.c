// QMK's I2C driver, with the module on the bus.
#include "bench.h"
#include "i2c_master.h"
#include "quantum.h"

static bool i2c_is_on;
void i2c_init(void) { i2c_is_on = true; }
void palSetLineMode(pin_t pin, int mode) { stop("a bus that nothing holds"); }

// The address is the 7 bits of the chip's, and one for the driver
static i2c_status_t status(uint8_t address, bool answered, uint16_t timeout) {
    if (timeout > 10) stop("the whole keyboard waits for a bus that hangs");
    return i2c_is_on && !(address & 1) && answered ? I2C_STATUS_SUCCESS : -1;
}
i2c_status_t i2c_transmit(uint8_t address, const uint8_t *data, uint16_t length, uint16_t timeout) {
    return status(address, module_i2c_write(address >> 1, data, length), timeout);
}
i2c_status_t i2c_transmit_and_receive(uint8_t address, const uint8_t *data, uint16_t length, uint8_t *into, uint16_t into_length,
                                      uint16_t timeout) {
    return status(address, module_i2c_read(address >> 1, data, length, into, into_length), timeout);
}

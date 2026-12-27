// See chip.h.
#include "chip.h"
#include <string.h>
#include "port.h"

#define WRITE_TRIES 40                      // of half a millisecond: a chip takes 5 ms, or 10

bool chip_read(uint16_t at, uint8_t *into, uint8_t count) {
    const uint8_t from[] = {at >> 8, at};
    return port_i2c_read(CHIP_ADDRESS, from, sizeof(from), into, count);
}

bool chip_write(uint16_t at, const uint8_t *data, uint8_t count) {
    uint8_t message[2 + CHIP_PAGE] = {at >> 8, at};
    if (!count || at % CHIP_PAGE + count > CHIP_PAGE) return false;
    memcpy(message + 2, data, count);
    if (!port_i2c_write(CHIP_ADDRESS, message, 2 + count)) return false;
    uint8_t first;
    for (uint8_t i = 0; i < WRITE_TRIES; i++) {                         // it doesn't answer while it writes
        port_wait_us(500);
        if (chip_read(at, &first, 1)) return true;
    }
    return false;
}

// See quantum.h.
#pragma once
#include <stdint.h>

typedef int16_t i2c_status_t;

#define I2C_STATUS_SUCCESS 0

void i2c_init(void);
i2c_status_t i2c_transmit(uint8_t address, const uint8_t *data, uint16_t length, uint16_t timeout);
i2c_status_t i2c_transmit_and_receive(uint8_t address, const uint8_t *data, uint16_t length, uint8_t *into, uint16_t into_length,
                                      uint16_t timeout);

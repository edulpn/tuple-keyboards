// tuple_module.h on an RP2040, as an I2C target on one of its two I2C blocks.
#pragma once
#include "hardware/i2c.h"

void rp2040_joins(i2c_inst_t *i2c, uint8_t sda, uint8_t scl, uint8_t news);
void rp2040_calls(void);                    // again and again: tells the keyboard when there is something new

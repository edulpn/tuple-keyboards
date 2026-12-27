// The cartridge's memory chip: a 24C32, or any I2C EEPROM with 16-bit addresses and pages of 32 bytes or more.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define CHIP_ADDRESS 0x50
#define CHIP_PAGE 32

bool chip_read(uint16_t at, uint8_t *into, uint8_t count);
bool chip_write(uint16_t at, const uint8_t *data, uint8_t count);       // within one page; waits until the chip is done

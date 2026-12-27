// The description of the cartridge in the other half, on the half that talks to the computer. The other half says how long its description
// is and its checksum; this one asks for the bytes, a few at a time, as often as it takes. Both firmwares bring their own way of asking.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "description.h"

void other_has(uint16_t length, uint16_t crc);                          // length 0: no cartridge
bool other_wants(uint16_t *from);                                       // whether bytes are missing, and from where on
void other_gave(uint16_t from, const uint8_t *data, uint8_t count);     // bytes that weren't asked for are dropped
const description_t *other_description(void);                           // NULL until it is complete

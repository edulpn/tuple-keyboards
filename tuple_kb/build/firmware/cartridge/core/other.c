// See other.h.
#include "other.h"
#include <stddef.h>
#include <string.h>

// Two of each: what is being read doesn't touch what is in use, as ZMK does both at once.
static uint8_t bytes[2][DESCRIPTION_MAX];
static description_t descriptions[2];
static uint8_t in_use;
static uint16_t length, crc, have;
static bool complete;

static uint16_t crc_of(const uint8_t *header) {
    return header[6] | header[7] << 8;
}

void other_has(uint16_t new_length, uint16_t new_crc) {
    if (new_length == length && new_crc == crc) return;
    complete = false;
    length = new_length <= DESCRIPTION_MAX ? new_length : 0;
    crc = new_crc;
    have = 0;
}

bool other_wants(uint16_t *from) {
    *from = have;
    return have < length;
}

static void finish(void) {
    uint8_t spare = !in_use;
    if (crc_of(bytes[spare]) != crc || description_parse(bytes[spare], length, &descriptions[spare])) {
        have = 0;                           // once more from the start
        return;
    }
    in_use = spare;
    complete = true;
}

void other_gave(uint16_t from, const uint8_t *data, uint8_t count) {
    if (from != have || have >= length) return;
    if (count > length - have) count = length - have;
    memcpy(bytes[!in_use] + have, data, count);
    have += count;
    if (have == length) finish();
}

const description_t *other_description(void) {
    return complete ? &descriptions[in_use] : NULL;
}

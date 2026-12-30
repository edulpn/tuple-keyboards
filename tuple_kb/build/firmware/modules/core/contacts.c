// See contacts.h.
#include "contacts.h"
#include "bay.h"

#define BOUNCES_MS 5                        // as long as this a contact has to stay as it is before it counts

static const line_t *lines;
static uint8_t count, seen, on, turned_round;
static uint32_t seen_at;

static uint8_t look(void) {
    uint8_t now = 0;
    for (uint8_t i = 0; i < count; i++) now |= !port_read(lines[i]) << i;
    return now ^ turned_round;
}

void contacts_start(const line_t *of, uint8_t how_many, bool own_pulls, bool counts_open) {
    lines = of;
    count = how_many;
    turned_round = counts_open ? (1 << how_many) - 1 : 0;
    seen = on = 0;
    for (uint8_t i = 0; i < count; i++) (own_pulls ? port_input : port_input_high)(lines[i]);
}

void contacts_task(void) {
    uint8_t now = look();
    if (now != seen) seen_at = port_now();
    else if (seen != on && port_now() - seen_at >= BOUNCES_MS) on = seen;
    seen = now;
}

uint8_t contacts_on(void) {
    return on;
}

uint8_t contacts_lines(bool high) {
    uint8_t bits = 0;
    for (uint8_t i = 0; i < count; i++)
        if (((seen ^ turned_round) >> i & 1) == high) bits |= 1 << lines[i];
    return bits;
}

uint16_t contacts_rest(void) {
    return seen == on ? FOREVER : BOUNCES_MS;
}

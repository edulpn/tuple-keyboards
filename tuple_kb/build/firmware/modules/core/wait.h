// A wait in ms, however long ago it began: the clock goes round every 50 days.
#pragma once
#include <stdint.h>
#include "port.h"

typedef struct {
    uint32_t since;
    uint16_t ms;
} wait_t;

static inline void wait_for(wait_t *wait, uint16_t ms) {
    *wait = (wait_t){port_now(), ms};
}

static inline uint16_t wait_left(const wait_t *wait) {
    uint32_t waited = port_now() - wait->since;
    return waited < wait->ms ? wait->ms - waited : 0;
}

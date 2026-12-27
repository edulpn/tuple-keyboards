// See hand.h.
#include "hand.h"
#include "port.h"

static uint32_t typed_at;
static bool typed;

void hand_types(void) {
    typed_at = port_now();
    typed = true;
}

bool hand_is_typing(uint16_t ms) {
    typed = typed && port_now() - typed_at < UINT16_MAX;        // the clock goes round
    return typed && port_now() - typed_at < ms;
}

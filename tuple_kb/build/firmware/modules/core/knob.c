// See knob.h.
#include "knob.h"
#include "port.h"

#define A LINE_GPIO1
#define B LINE_GPIO2
#define RESTS_MS 300                        // as long as this nobody holds a knob between two clicks

static uint8_t per_click;                   // 0: there is no knob
static uint8_t contacts;
static int8_t steps, clicks;
static uint32_t changed_at;

// Which way one change of the contacts goes, by their old state (upper two bits) and the new one. A bounce goes there and back.
static const int8_t ways[16] = {0, 1, -1, 0, -1, 0, 0, 1, 1, 0, 0, -1, 0, -1, 1, 0};

static uint8_t look(void) {
    return port_read(A) | port_read(B) << 1;
}

void knob_start(uint8_t of) {
    per_click = of;
    port_input(A);
    port_input(B);
    contacts = look();
    steps = clicks = 0;
}

void knob_task(void) {
    if (!per_click) return;
    uint8_t now = look();
    if (now == contacts) return;
    if (port_now() - changed_at >= RESTS_MS) steps = 0;         // it was at a click, wherever it was when the controller started
    changed_at = port_now();
    steps += ways[contacts << 2 | now];
    contacts = now;
    clicks += steps / per_click;
    steps %= per_click;
}

int8_t knob_take(void) {
    int8_t taken = clicks;
    clicks = 0;
    return taken;
}

uint8_t knob_lines(void) {
    return per_click ? 1 << A | 1 << B : 0;
}

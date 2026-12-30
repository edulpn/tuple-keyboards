// See knob.h.
#include "knob.h"
#include "port.h"

#define A LINE_GPIO1
#define B LINE_GPIO2
#define OPEN 3                              // both

static uint8_t per_click;                   // 0: there is no knob
static uint8_t contacts;
static int8_t steps, clicks;

// Which way one change of the contacts goes, by their old state (upper two bits) and the new one. A bounce goes there and back.
static const int8_t ways[16] = {0, 1, -1, 0, -1, 0, 0, 1, 1, 0, 0, -1, 0, -1, 1, 0};

// Between two clicks one contact is open and one closed. That says where the knob is whatever was missed, and however slowly it is turned.
static bool is_at_click(void) {
    return contacts == OPEN || (contacts == 0 && per_click == 2);
}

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
    steps += ways[contacts << 2 | now];
    contacts = now;
    if (!is_at_click()) return;
    clicks += steps / per_click;
    steps = 0;
}

int8_t knob_take(void) {
    int8_t taken = clicks;
    clicks = 0;
    return taken;
}

uint8_t knob_lines(bool high) {
    uint8_t would = high ? ~contacts : contacts;
    return per_click ? (would & 1) << A | (would >> 1 & 1) << B : 0;
}

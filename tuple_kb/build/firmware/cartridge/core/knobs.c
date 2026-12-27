// See knobs.h.
#include "knobs.h"
#include <string.h>

#define REST_MS 300                         // as long as this nobody holds a knob between two detents

typedef struct {
    knob_t lines;
    uint8_t contacts;
    int16_t steps;                          // of the contacts, that didn't make a whole detent yet
    int8_t unsure, detents;
    uint32_t changed;                       // when the contacts did, last
} turning_t;

static turning_t knobs[MAX_KNOBS];
static uint8_t count;

static uint8_t contacts(const knob_t *lines) {
    return port_read(lines->a) | port_read(lines->b) << 1;
}

static void set_up(line_t line, bool pull_ups) {
    if (pull_ups) port_input(line);
    else port_input_high(line);
}

void knobs_start(const description_t *description) {
    count = description->knob_count;
    for (uint8_t i = 0; i < count; i++) {
        set_up(description->knobs[i].a, description->knobs[i].pull_ups);
        set_up(description->knobs[i].b, description->knobs[i].pull_ups);
        knobs[i] = (turning_t){.lines = description->knobs[i]};
        port_wait_us(50);                   // for the pull-ups
        knobs[i].contacts = contacts(&knobs[i].lines);
    }
}

void knobs_stop(void) {
    count = 0;
    memset(knobs, 0, sizeof(knobs));
}

uint8_t knobs_lines(void) {
    uint8_t lines = 0;
    for (uint8_t i = 0; i < count; i++) lines |= 1 << knobs[i].lines.a | 1 << knobs[i].lines.b;
    return lines;
}

// Which way one change of the contacts goes, by their old state (upper two bits) and the new one. A bounce goes there and back.
static const int8_t ways[16] = {0, 1, -1, 0, -1, 0, 0, 1, 1, 0, 0, -1, 0, -1, 1, 0};

bool knobs_task(void) {
    bool unsure = false;
    for (uint8_t i = 0; i < count; i++) {
        turning_t *knob = &knobs[i];
        uint8_t now = contacts(&knob->lines);
        if (now == knob->contacts) continue;
        if (port_now() - knob->changed >= REST_MS) knob->steps = 0;     // it was at a detent, wherever it was when it went in
        knob->changed = port_now();
        knob->steps += ways[knob->contacts << 2 | now];
        knob->contacts = now;
        knob->unsure += knob->steps / knob->lines.steps;
        knob->steps %= knob->lines.steps;
    }
    for (uint8_t i = 0; i < count; i++) unsure |= knobs[i].unsure;
    return unsure;
}

void knobs_confirm(void) {
    for (uint8_t i = 0; i < count; i++) {
        knobs[i].detents += knobs[i].unsure;
        knobs[i].unsure = 0;
    }
}

int8_t knobs_take(uint8_t knob) {
    int8_t taken = knobs[knob].detents;
    knobs[knob].detents = 0;
    return taken;
}

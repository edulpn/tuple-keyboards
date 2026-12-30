// See bay.h.
#include "bay.h"
#include <stddef.h>
#include "contacts.h"
#include "knob.h"
#include "pointer.h"
#include "screen.h"

#define SETTLE_US 100                       // for a line that only has the controller's own pull-up or pull-down

static bool turned;
static const module_t *module;              // NULL: none with resistors

static bool reads_high(line_t line, void (*pull)(line_t line)) {
    pull(line);
    port_wait_us(SETTLE_US);
    return port_read(line);
}

static strap_t read_strap(line_t line) {
    strap_t strap = !reads_high(line, port_input_high) ? STRAP_LOW : reads_high(line, port_input_low) ? STRAP_HIGH : STRAP_OPEN;
    port_input(line);
    return strap;
}

static const module_t *find(strap_t miso, strap_t cs) {
    for (uint8_t i = 0; i < module_count; i++)
        if (modules[i].miso == miso && modules[i].cs == cs) return &modules[i];
    return NULL;
}

// Resistors that no module here has are a newer module's, and nobody knows what its lines may be used for. Then nothing here starts.
void bay_start(bool on_rhs) {
    port_input_high(LINE_CS);               // or a sensor could think that it is meant, and drive the other line
    strap_t miso = read_strap(LINE_MISO), cs = read_strap(LINE_CS);
    module = find(miso, cs);
    if (miso == STRAP_OPEN && cs == STRAP_OPEN) pointer_start(on_rhs);
    turned = on_rhs;
    if (!module) return;
    contacts_start(module->key_lines, module->keys);
    if (module->knob) knob_start(module->knob);
    if (module->screen) screen_start(module->screen, on_rhs);
}

void bay_task(void) {
    pointer_task();
    contacts_task();
    knob_task();
    screen_task();
}

void bay_sleep(void) {
    pointer_sleep();
    screen_sleep();
}

uint16_t bay_keys(void) {
    uint16_t bits = 0;
    if (!module) return 0;
    for (uint8_t i = 0; i < module->keys; i++)
        if (contacts_closed() >> i & 1) bits |= 1 << (turned ? module->keys - 1 - i : i);
    return bits << module->first_key;
}

int8_t bay_turned(void) {
    return knob_take();
}

uint16_t bay_rest(void) {
    uint16_t rest = pointer_rest(), others[] = {contacts_rest(), screen_rest()};
    for (uint8_t i = 0; i < sizeof(others) / sizeof(others[0]); i++)
        if (others[i] < rest) rest = others[i];
    return rest;
}

uint8_t bay_lines(bool high, uint8_t were_high) {
    return pointer_lines(high) | ((contacts_lines() | knob_lines()) & (high ? ~were_high : were_high));
}

uint8_t bay_wakes(void) {
    return contacts_lines();
}

bool bay_has_checks(void) {
    return pointer_has_checks();
}

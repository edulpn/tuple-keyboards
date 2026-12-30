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

// Nothing here may hold a line that a module joins to another one, not even the pull-ups that a controller can start with. CS is only ever
// held low: high is where a sensor may well keep its own. It is high while the other line is read, or a sensor could think that it is meant.
static void read_straps(strap_t *miso, strap_t *cs) {
    for (line_t line = 0; line < LINES; line++) port_input(line);
    *cs = reads_high(LINE_CS, port_input_high) ? STRAP_OPEN : STRAP_LOW;
    *miso = !reads_high(LINE_MISO, port_input_high) ? STRAP_LOW : reads_high(LINE_MISO, port_input_low) ? STRAP_HIGH : STRAP_OPEN;
}

static void release_all_but(uint8_t used) {
    for (line_t line = 0; line < LINES; line++)
        if (!(used >> line & 1)) port_release(line);
}

static const module_t *find(strap_t miso, strap_t cs) {
    for (uint8_t i = 0; i < module_count; i++)
        if (modules[i].miso == miso && modules[i].cs == cs) return &modules[i];
    return NULL;
}

// Resistors that no module here has are a newer module's, and nobody knows what its lines may be used for. Then nothing here starts.
void bay_start(bool on_rhs) {
    strap_t miso, cs;
    read_straps(&miso, &cs);
    release_all_but(0);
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
    release_all_but(contacts_lines(true) | contacts_lines(false));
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

uint8_t bay_lines(bool high) {
    return pointer_lines(high) | contacts_lines(high) | knob_lines(high);
}

uint8_t bay_wakes(bool high) {              // also a key that something lies on, once that is taken away
    return contacts_lines(high);
}

bool bay_has_checks(void) {
    return pointer_has_checks();
}

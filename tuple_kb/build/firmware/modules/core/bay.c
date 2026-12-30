// See bay.h.
#include "bay.h"
#include <stddef.h>
#include "contacts.h"
#include "knob.h"
#include "own.h"
#include "pointer.h"
#include "screen.h"
#include "wait.h"

#define SETTLE_US 100                       // for a line that only has the controller's own pull-up or pull-down

#define ASK_MS 100                          // one with an address may take a while to start
#define TRIES 20
#define SELDOM_MS 60000

static bool turned;
static strap_t miso, cs;
static const module_t *module;              // NULL: none with resistors
static bool asks;                           // for one with an address
static uint8_t tries;
static wait_t next;

static bool reads_high(line_t line, void (*pull)(line_t line)) {
    pull(line);
    port_wait_us(SETTLE_US);
    return port_read(line);
}

// Nothing here may hold a line that a module joins to another one, not even the pull-ups that a controller can start with. CS is only ever
// held low: high is where a sensor may well keep its own. It is high while the other line is read, or a sensor could think that it is meant.
static void read_straps(void) {
    for (line_t line = 0; line < LINES; line++) port_input(line);
    cs = reads_high(LINE_CS, port_input_high) ? STRAP_OPEN : STRAP_LOW;
    miso = !reads_high(LINE_MISO, port_input_high) ? STRAP_LOW : reads_high(LINE_MISO, port_input_low) ? STRAP_HIGH : STRAP_OPEN;
}

static void release_all_but(uint8_t used) {
    for (line_t line = 0; line < LINES; line++)
        if (!(used >> line & 1)) port_release(line);
}

static void begin(const module_t *found) {
    module = found;
    // A switch is on while it points away from the user. In the right half the contact that it closes then is the other one
    contacts_start(module->key_lines, module->sensor == OWN ? 0 : module->keys, module->own_pulls, module->own_pulls && turned);
    if (module->knob) knob_start(module->knob);
    if (module->screen) screen_start(module->screen, turned);
    if (module->sliders) sliders_start(module->sliders, on_battery);
    if (module->sensor) pointer_start(module->sensor, turned);
    if (module->sensor == OWN) own_start(turned);
}

static bool answers(uint8_t address) {
    uint8_t anything;
    return port_i2c_read(address, (const uint8_t[]){0}, 1, &anything, 1);
}

static void look_for_module(void) {
    asks = false;
    for (uint8_t i = 0; i < module_count; i++) {
        const module_t *one = &modules[i];
        if (one->miso != miso || one->cs != cs) continue;
        if (!one->address || answers(one->address)) {
            asks = false;
            begin(one);
            return;
        }
        asks = true;
    }
    if (tries < TRIES) tries++;
    wait_for(&next, tries < TRIES ? ASK_MS : SELDOM_MS);
}

// Resistors that no module here has are a newer module's, and nobody knows what its lines may be used for. Then nothing here starts.
void bay_start(bool on_rhs) {
    turned = on_rhs;
    module = NULL;
    tries = 0;
    read_straps();
    release_all_but(0);
    look_for_module();
    if (miso == STRAP_OPEN && cs == STRAP_OPEN) pointer_start(NO_SENSOR, on_rhs);
}

void bay_task(void) {
    if (asks && !wait_left(&next)) look_for_module();
    pointer_task();
    contacts_task();
    knob_task();
    screen_task();
    sliders_task();
    own_task();
}

void bay_sleep(void) {
    asks = false;
    pointer_sleep();
    screen_sleep();
    sliders_sleep();
    own_sleep();
    release_all_but(bay_wakes(true) | bay_wakes(false));
}

void bay_show(uint8_t layer, bool caps) {
    screen_show(layer, caps);
    own_show(layer, caps);
}

void bay_light(bool on) {
    screen_light(on);
    own_light(on);
}

// One that has the resistors but doesn't answer yet, or that nobody knows, may be such a module
bool bay_dims_leds(void) {
    return module ? module->dims_leds : miso != STRAP_OPEN || cs != STRAP_OPEN;
}

uint16_t bay_keys(void) {
    uint16_t bits = 0;
    if (!module) return 0;
    if (module->sensor == OWN) return own_keys() << module->first_key;
    for (uint8_t i = 0; i < module->keys; i++)
        if (contacts_on() >> i & 1) bits |= 1 << (turned ? module->keys - 1 - i : i);
    return bits << module->first_key;
}

uint16_t bay_switches(void) {
    return module && module->own_pulls ? bay_keys() : 0;
}

int8_t bay_turned(uint8_t which) {
    if (!which) return knob_take() + own_take();
    if (!module || which > module->sliders) return 0;
    return turned ? -sliders_take(module->sliders - which) : sliders_take(which - 1);
}

uint16_t bay_rest(void) {
    uint16_t rest = asks ? wait_left(&next) : FOREVER;
    const uint16_t others[] = {pointer_rest(), contacts_rest(), screen_rest(), sliders_rest(), own_rest()};
    for (uint8_t i = 0; i < sizeof(others) / sizeof(others[0]); i++)
        if (others[i] < rest) rest = others[i];
    return rest;
}

uint8_t bay_lines(bool high) {
    return pointer_lines(high) | contacts_lines(high) | knob_lines(high);
}

uint8_t bay_wakes(bool high) {              // also a key that something lies on, once that is taken away. Not a switch: what holds its line
                                            // high goes off with the controller's supply, and that would look like one that is on
    return module && module->own_pulls ? 0 : contacts_lines(high);
}

bool bay_has_checks(void) {
    return pointer_has_checks();
}

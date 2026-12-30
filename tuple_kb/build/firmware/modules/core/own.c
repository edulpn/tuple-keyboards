// See own.h.
#include "own.h"
#include <string.h>
#include "bay.h"
#include "sensors.h"
#include "wait.h"

#define NEWS LINE_GPIO1                     // it holds that low while it has something to say
#define RETRY_MS 100

static bool there, stale;
static uint8_t told[OWN_TOLD_LENGTH] = {[OWN_TOLD_FLAGS] = OWN_LIT};
static uint8_t last[OWN_LENGTH];            // that it said
static bool known, behind;                  // there is such a last time; and it may have said more since, though its line is high
static int8_t clicks;
static wait_t next;

static void set(uint8_t at, uint8_t bits, uint8_t to) {
    uint8_t now = (told[at] & ~bits) | to;
    stale |= now != told[at];
    told[at] = now;
}

void own_start(bool on_rhs) {
    set(OWN_TOLD_FLAGS, OWN_TURNED, on_rhs ? OWN_TURNED : 0);
    there = stale = true;
    known = false;
    clicks = 0;
    wait_for(&next, 0);
}

void own_show(uint8_t layer, bool caps) {
    set(OWN_TOLD_LAYER, 0xFF, layer);
    set(OWN_TOLD_FLAGS, OWN_CAPS, caps ? OWN_CAPS : 0);
}

void own_light(bool on) {
    set(OWN_TOLD_FLAGS, OWN_LIT, on ? OWN_LIT : 0);
}

void own_task(void) {
    if (own_rest()) return;
    stale = !port_i2c_write(OWN_ADDRESS, told, sizeof(told));
    wait_for(&next, stale ? RETRY_MS : 0);
}

uint16_t own_rest(void) {
    return there && stale ? wait_left(&next) : FOREVER;
}

uint8_t own_keys(void) {
    return last[OWN_PRESSED];
}

int8_t own_take(void) {
    int8_t taken = clicks;
    clicks = 0;
    return taken;
}

void own_sleep(void) {
    own_light(false);
    own_task();
    there = false;
}

static bool ask(uint8_t *into, uint8_t count) {
    return port_i2c_read(OWN_ADDRESS, (const uint8_t[]){0}, 1, into, count) && into[OWN_ID] == OWN_MAGIC;
}

static int16_t start(const pointing_t *settings, uint8_t step) {
    (void)settings, (void)step;
    uint8_t now[OWN_LENGTH];
    port_input_high(NEWS);
    last[OWN_PRESSED] = 0;                  // of one that no longer answers
    if (!ask(now, sizeof(now))) return START_FAILED;
    if (!known || now[OWN_FLAGS] & OWN_NEW) memcpy(last, now, sizeof(last));        // else it goes on from what it said before
    known = behind = stale = true;
    return START_DONE;
}

static int16_t since(const uint8_t *now, uint8_t at) {
    return (int16_t)((now[at] | now[at + 1] << 8) - (last[at] | last[at + 1] << 8));
}

static bool look(const pointing_t *settings, motion_t *motion) {
    (void)settings;
    uint8_t now[OWN_LENGTH];
    if (!behind && port_read(NEWS)) return true;
    if (!ask(now, sizeof(now))) return false;
    behind = false;
    motion->news = true;
    motion->held = now[OWN_BUTTONS];
    if (now[OWN_FLAGS] & OWN_NEW) {         // it counts from the start again
        stale = true;
    } else {
        motion->x = since(now, OWN_X);
        motion->y = since(now, OWN_Y);
        motion->h = since(now, OWN_H);
        motion->v = since(now, OWN_V);
        clicks += (int8_t)(now[OWN_CLICKS] - last[OWN_CLICKS]);
    }
    memcpy(last, now, sizeof(last));
    return true;
}

static bool works(const pointing_t *settings) {
    (void)settings;
    uint8_t id[1];                          // no more: once it has all been read, its news is no longer new
    return ask(id, sizeof(id));
}

const sensor_driver_t own_driver = {.start = start, .look = look, .works = works, .event_line = NEWS, .says_as_seen = true};

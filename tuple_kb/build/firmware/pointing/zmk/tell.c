// See pointing.h. What the half without the computer tells goes over ZMK's link, and central.c gets it there.
#define DT_DRV_COMPAT tuple_pointing

#include "pointing.h"
#include <zephyr/device.h>
#include <zephyr/input/input.h>
#include <zephyr/kernel.h>

#define BUTTONS 3

DEVICE_DT_INST_DEFINE(0, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_INPUT_INIT_PRIORITY, NULL);

static pointer_t told;
static uint8_t left;                        // to be told this time
static volatile bool on_its_way;            // what was told last is still in the queue

static void arrives(struct input_event *event, void *unused) {
    if (event->sync) on_its_way = false;
}

INPUT_CALLBACK_DEFINE(DEVICE_DT_INST_GET(0), arrives, NULL);

// Zephyr has a queue for these, and forgets what doesn't fit. It doesn't wait for room on the work queue, where this runs.
static bool one(uint8_t type, uint16_t code, int32_t value) {
    bool last = !--left;
    if (last) on_its_way = true;
    bool fits = !input_report(DEVICE_DT_INST_GET(0), type, code, value, last, K_NO_WAIT);
    if (last && !fits) on_its_way = false;
    return fits;
}

static bool movement(uint16_t code, int16_t by) {
    return by && one(INPUT_EV_REL, code, by);
}

// Mouse keys go through the same queue, and ZMK gives each only one try: a button whose end doesn't fit would stay down for good. While the
// radio is busy the queue moves on slowly, so movement waits until the last of it has come out. Buttons don't, or a tap could be over by then.
bool tell(pointer_t all) {
    if (on_its_way && all.buttons == told.buttons) return false;
    int16_t x = all.x - told.x, y = all.y - told.y;
    int8_t h = all.h - told.h, v = all.v - told.v;
    uint8_t changed = all.buttons ^ told.buttons;
    left = !!x + !!y + !!h + !!v + POPCOUNT(changed);
    if (movement(INPUT_REL_X, x)) told.x = all.x;
    if (movement(INPUT_REL_Y, y)) told.y = all.y;
    if (movement(INPUT_REL_HWHEEL, h)) told.h = all.h;
    if (movement(INPUT_REL_WHEEL, v)) told.v = all.v;
    for (int i = 0; i < BUTTONS; i++)
        if (changed & BIT(i) && one(INPUT_EV_KEY, INPUT_BTN_0 + i, all.buttons >> i & 1)) told.buttons ^= BIT(i);
    return !((all.x - told.x) | (all.y - told.y) | (all.h - told.h) | (all.v - told.v) | (all.buttons ^ told.buttons));
}

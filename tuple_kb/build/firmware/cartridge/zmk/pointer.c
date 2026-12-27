// Passes on what the cartridge's pointer has done since the last time, as an input device of Zephyr's.
#define DT_DRV_COMPAT tuple_cartridge_pointer

#include "../core/pointer.h"
#include <zephyr/device.h>
#include <zephyr/input/input.h>
#include "zmk.h"

#define BUTTONS 3
#define PATIENCE K_MSEC(10)

DEVICE_DT_INST_DEFINE(0, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_INPUT_INIT_PRIORITY, NULL);

static pointer_t told;
static uint8_t left;                        // to be told this time

// Zephyr has a queue for these, and forgets what doesn't fit. That is then told the next time.
static bool tell(uint8_t type, uint16_t code, int32_t value) {
    left--;
    return !input_report(DEVICE_DT_INST_GET(0), type, code, value, !left, PATIENCE);
}

static bool tell_movement(uint16_t code, int16_t by) {
    return by && tell(INPUT_EV_REL, code, by);
}

void pointer_report(void) {
    pointer_t now = pointer;
    int16_t x = now.x - told.x, y = now.y - told.y;
    int8_t h = now.h - told.h, v = now.v - told.v;
    uint8_t changed = now.buttons ^ told.buttons;
    left = !!x + !!y + !!h + !!v + POPCOUNT(changed);
    if (tell_movement(INPUT_REL_X, x)) told.x = now.x;
    if (tell_movement(INPUT_REL_Y, y)) told.y = now.y;
    if (tell_movement(INPUT_REL_HWHEEL, h)) told.h = now.h;
    if (tell_movement(INPUT_REL_WHEEL, v)) told.v = now.v;
    for (int i = 0; i < BUTTONS; i++)
        if (changed & BIT(i) && tell(INPUT_EV_KEY, INPUT_BTN_0 + i, now.buttons >> i & 1)) told.buttons ^= BIT(i);
}

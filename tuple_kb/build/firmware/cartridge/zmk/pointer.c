// Passes on what the cartridge's pointer has done since the last time, as an input device of Zephyr's.
#define DT_DRV_COMPAT tuple_cartridge_pointer

#include "../core/pointer.h"
#include <zephyr/device.h>
#include <zephyr/input/input.h>
#include "zmk.h"

#define BUTTONS 3
#define PATIENCE K_MSEC(10)

DEVICE_DT_INST_DEFINE(0, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_INPUT_INIT_PRIORITY, NULL);

typedef struct {
    uint8_t type;
    uint16_t code;
    int32_t value;
} news_t;

static news_t news[4 + BUTTONS];
static size_t count;

static void add(uint8_t type, uint16_t code, int32_t value) {
    news[count++] = (news_t){type, code, value};
}

static void add_movement(uint16_t code, int16_t by) {
    if (by) add(INPUT_EV_REL, code, by);
}

void pointer_report(void) {
    static pointer_t told;
    pointer_t now = pointer;
    count = 0;
    add_movement(INPUT_REL_X, now.x - told.x);
    add_movement(INPUT_REL_Y, now.y - told.y);
    add_movement(INPUT_REL_HWHEEL, (int8_t)(now.h - told.h));
    add_movement(INPUT_REL_WHEEL, (int8_t)(now.v - told.v));
    for (int i = 0; i < BUTTONS; i++)
        if ((now.buttons ^ told.buttons) & BIT(i)) add(INPUT_EV_KEY, INPUT_BTN_0 + i, now.buttons >> i & 1);
    for (size_t i = 0; i < count; i++) input_report(DEVICE_DT_INST_GET(0), news[i].type, news[i].code, news[i].value, i == count - 1, PATIENCE);
    told = now;
}

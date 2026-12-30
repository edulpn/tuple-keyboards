// See sliders.h.
#include "sliders.h"
#include "bay.h"
#include "wait.h"

#define ADDRESS 0x48
#define RESULT 0x00
#define CONFIG 0x01
#define ONE_LOOK 0xC3                       // now, once, up to 4.096 V. Bits 4 and 5 are the slider
#define FASTEST 0xE3                        // 860 times a second, and its alarm off
#define TAKES_MS 3                          // 1.3, and a millisecond that has begun counts as one

#define STEPS 20                            // from one end to the other, as many as Linux has for its volume. macOS has 16
#define FULL 25200                          // the far end, a little less than what it gives at the lowest supply
#define STEP (FULL / STEPS)
#define MORE_AT_AN_END 50                   // however far apart it and the volume were: as many as Windows has
#define STAYS (STEP * 3 / 4)                // it stays at a step until it is this far from its middle, so that it never trembles
#define PAUSE_MS 3                          // between two looks, which go round all sliders
#define PAUSE_ON_BATTERY_MS 25              // while nobody has moved any lately
#define LATELY_MS 1000
#define RETRY_MS 1000

typedef struct {
    bool known;                             // where it is. The first look says it, and nothing is told of that
    int8_t at;
    int8_t owed, more, turned;              // steps that are still to be told, one at each look; those after them, at an end; and those
                                            // that may be taken
} slider_t;

static slider_t sliders[MAX_SLIDERS];
static uint8_t count, now;                  // 0: there are none
static bool saves, looking;
static wait_t next, lately;

void sliders_start(uint8_t how_many, bool battery) {
    count = how_many;
    saves = battery;
    now = 0;
    looking = false;
    for (uint8_t i = 0; i < MAX_SLIDERS; i++) sliders[i] = (slider_t){0};
    wait_for(&next, 0);
    wait_for(&lately, 0);
}

static bool begin_look(void) {
    return port_i2c_write(ADDRESS, (const uint8_t[]){CONFIG, ONE_LOOK | now << 4, FASTEST}, 3);
}

static void moves_to(slider_t *slider, int32_t value) {
    int32_t away = value - slider->at * STEP;
    if (slider->known && away < STAYS && away > -STAYS) return;
    int8_t to = value >= FULL ? STEPS : value <= 0 ? 0 : (value + STEP / 2) / STEP;
    if (slider->known && to != slider->at) {
        slider->owed += to - slider->at;
        slider->more = to == STEPS ? MORE_AT_AN_END : to == 0 ? -MORE_AT_AN_END : 0;
        wait_for(&lately, LATELY_MS);
    }
    slider->at = to;
    slider->known = true;
}

static bool end_look(void) {
    uint8_t value[2];
    if (!port_i2c_read(ADDRESS, (const uint8_t[]){RESULT}, 1, value, 2)) return false;
    slider_t *slider = &sliders[now];
    moves_to(slider, (int16_t)(value[0] << 8 | value[1]));
    int8_t *from = slider->owed ? &slider->owed : &slider->more;
    int8_t one = (*from > 0) - (*from < 0);
    *from -= one;
    slider->turned += one;
    if (slider->owed || slider->more) wait_for(&lately, LATELY_MS);
    now = (now + 1) % count;
    return true;
}

void sliders_task(void) {
    if (!count || wait_left(&next)) return;
    bool answers = looking ? end_look() : begin_look();
    looking = answers && !looking;
    wait_for(&next, !answers ? RETRY_MS : looking ? TAKES_MS : saves && !wait_left(&lately) ? PAUSE_ON_BATTERY_MS : PAUSE_MS);
}

int8_t sliders_take(uint8_t which) {
    int8_t taken = sliders[which].turned;
    sliders[which].turned = 0;
    return taken;
}

uint16_t sliders_rest(void) {
    return count ? wait_left(&next) : FOREVER;
}

void sliders_sleep(void) {                  // it sleeps by itself after each look
    count = 0;
}

// See use.h.
#include "use.h"
#include <stdlib.h>
#include "hand.h"
#include "settings.h"

#define REMEMBERED_STEPS 4                  // of scrolling, for which way it goes
#define SLOW 3                              // times slower
#define ONE 1024                            // the sine of a right angle
#define PERCENT 100

// Of steps of 5 degrees
static const int16_t sine[] = {0, 89, 178, 265, 350, 433, 512, 587, 658, 724, 784, 839, 887};
static const int16_t cosine[] = {1024, 1020, 1008, 989, 962, 928, 887, 839, 784, 724, 658, 587, 512};

typedef struct {
    int32_t x, y, h, v;
} parts_t;

// A ball never rolls quite straight: of its two ways, across and along, only the one it mostly goes scrolls, or both when it goes about as
// far in each.
typedef struct {
    int32_t rest[2], went[2];
} scroll_t;

static parts_t rest[2];
static scroll_t scrolled[2];
static uint8_t down[2], brushed[2], moved_last;

pointer_t use_since(pointer_t before, pointer_t now) {
    now.x -= before.x;
    now.y -= before.y;
    now.h -= before.h;
    now.v -= before.v;
    return now;
}

// What a hand that types brushes against. A button that went down meanwhile stays out until it is let go of.
static pointer_t without_brushes(uint8_t half, pointer_t since, bool typing) {
    if (typing) {
        since.x = since.y = since.h = since.v = 0;
        brushed[half] |= since.buttons & ~down[half];
    }
    down[half] = since.buttons;
    brushed[half] &= since.buttons;
    since.buttons &= ~brushed[half];
    return since;
}

// Turned by the user's angle, in parts of ONE
static void turn(int8_t angle, int32_t *x, int32_t *y) {
    int32_t across = *x, along = *y, sin = angle < 0 ? -sine[-angle] : sine[angle], cos = cosine[abs(angle)];
    *x = across * cos - along * sin;
    *y = across * sin + along * cos;
}

static int16_t scroll(scroll_t *scroll, bool along, int32_t counts, int32_t step) {
    scroll->went[along] += abs(counts);
    if (scroll->went[0] + scroll->went[1] > REMEMBERED_STEPS * step) scroll->went[0] /= 2, scroll->went[1] /= 2;
    if (2 * scroll->went[along] >= scroll->went[!along]) return pointer_steps(&scroll->rest[along], counts, step);
    scroll->rest[along] = 0;
    return 0;
}

static void turn_into_scrolling(uint8_t half, int32_t x, int32_t y, uint16_t step, pointer_t *out) {
    int32_t wide = (int32_t)step * ONE / tuning_percent(tuning[half].scroll) * PERCENT;
    out->h = scroll(&scrolled[half], false, x, wide);
    out->v = scroll(&scrolled[half], true, -y, wide);
}

pointer_t use(uint8_t half, pointer_t since, keys_t keys) {
    const pointing_t *settings = pointing[half];
    const tuning_t *tuned = &tuning[half];
    if (!settings) return (pointer_t){0};
    since = without_brushes(half, since, !tuned->eager && hand_is_typing(settings->typing_ms));
    if (since.x || since.y || since.h || since.v) moved_last = half;

    pointer_t out = {.buttons = since.buttons};
    int32_t x = pointer_possible(since.x), y = pointer_possible(since.y), scrolling = tuning_percent(tuned->scroll);
    turn(tuned->angle, &x, &y);
    // Moving with a button held drags something, also while a layer is on in which it scrolls and which has the button
    if (settings->scroll_layers & keys.layers && !keys.held) {
        turn_into_scrolling(half, x, y, settings->scroll_step, &out);
    } else {
        int64_t speed = (int64_t)settings->speed * tuning_percent(tuned->speed) * (settings->slow_layers & keys.layers ? 1 : SLOW);
        out.x = pointer_steps(&rest[half].x, x * speed, ONE * PERCENT * PERCENT * SLOW);
        out.y = pointer_steps(&rest[half].y, y * speed, ONE * PERCENT * PERCENT * SLOW);
    }
    out.h += pointer_steps(&rest[half].h, since.h * scrolling, STEP_PARTS * PERCENT);
    out.v += pointer_steps(&rest[half].v, since.v * scrolling, STEP_PARTS * PERCENT);
    if (tuned->flipped) out.h = -out.h, out.v = -out.v;
    return out;
}

void use_tune(tune_t what) {
    if (!pointing[moved_last]) moved_last = !moved_last;
    tuning_change(moved_last, what);
}

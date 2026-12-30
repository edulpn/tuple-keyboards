// See use.h.
#include "use.h"
#include <stdlib.h>
#include "hand.h"
#include "port.h"

#define REMEMBERED_STEPS 4                  // of scrolling, for which way it goes
#define SLOW 3                              // times slower
#define ONE 1024                            // the sine of a right angle
#define PERCENT 100
#define MOST_STEPS 127                      // of the wheel in one report

// Of steps of 5 degrees
static const int16_t sine[] = {0, 89, 178, 265, 350, 433, 512, 587, 658, 724, 784, 839, 887};
static const int16_t cosine[] = {1024, 1020, 1008, 989, 962, 928, 887, 839, 784, 724, 658, 587, 512};

typedef struct {
    int32_t x, y;
} parts_t;

// A ball never rolls quite straight: of its two ways, across and along, only the one it mostly goes scrolls, or both when it goes about as
// far in each.
typedef struct {
    int32_t rest[2], went[2];
} scroll_t;

#define PAUSE_MS 1000                       // after which scrolling starts afresh

typedef enum { BY_LAYER, BY_FINGERS, WAYS_TO_SCROLL } way_t;

static parts_t rest[2];
static scroll_t scrolled[2][WAYS_TO_SCROLL];
static uint8_t down[2], brushed[2], moved_last;
static sensor_t sensors[2];                 // of each half, as far as it has said
static uint32_t held_layers;                // by keys that may turn out to be taps
static uint32_t moved_at[2];
static int32_t went_since;                  // counts, since the last of them went down
static bool has_scrolled;

#define BUTTON_LATE_MS 30                   // after its layer: ZMK's mouse keys take a queue
#define MOST_KEPT 8192                      // counts
static uint32_t waits_for;                  // the layers whose keys may turn out to be taps, while a button was pressed too
static bool decided;                        // since when they aren't
static uint32_t decided_at;
static parts_t kept[2];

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

// What is left of a step from the last time isn't meant now, nor is the way that it went.
static void forget_scrolling(uint8_t half) {
    scrolled[half][BY_LAYER] = (scroll_t){0};
}

// `x` and `y` are in parts of ONE
static void add_scrolling(uint8_t half, way_t way, int32_t x, int32_t y, uint16_t step, int32_t *h, int32_t *v) {
    int32_t wide = (int32_t)step * ONE * PERCENT / tuning_percent(tuning[half][sensors[half]].scroll);
    *h += scroll(&scrolled[half][way], false, x, wide);
    *v += scroll(&scrolled[half][way], true, -y, wide);
}

static int8_t wheel(int32_t steps, bool flipped) {
    if (abs(steps) > MOST_STEPS) steps = steps < 0 ? -MOST_STEPS : MOST_STEPS;
    return flipped ? -steps : steps;
}

static int32_t keep(int32_t kept, int32_t more) {
    kept += more;
    return kept > MOST_KEPT ? MOST_KEPT : kept < -MOST_KEPT ? -MOST_KEPT : kept;
}

static void stop_waiting(void) {
    waits_for = 0;
    kept[LHS] = kept[RHS] = (parts_t){0};
}

// While it isn't clear what a movement does, it is kept. It counts if there is a button then: without one it was the hand that clicked.
static void wait_for_button(uint8_t half, keys_t keys, int32_t *x, int32_t *y) {
    if (!waits_for) return;
    bool was_decided = decided;
    decided = !(waits_for & ~keys.layers);
    if (decided && !was_decided) decided_at = port_now();
    kept[half].x = keep(kept[half].x, *x);
    kept[half].y = keep(kept[half].y, *y);
    *x = keys.held ? kept[half].x : 0;
    *y = keys.held ? kept[half].y : 0;
    if (keys.held) kept[half] = (parts_t){0};
    if (decided && port_now() - decided_at > BUTTON_LATE_MS) stop_waiting();
}

pointer_t use(uint8_t half, pointer_t since, keys_t keys) {
    const pointing_t *settings = &pointing[since.sensor];
    const tuning_t *tuned = &tuning[half][since.sensor];
    if (!since.sensor) return (pointer_t){0};
    sensors[half] = since.sensor;
    since = without_brushes(half, since, !tuned->eager && hand_is_typing(settings->typing_ms));
    if (since.x || since.y || since.h || since.v) {
        if (port_now() - moved_at[half] > PAUSE_MS) forget_scrolling(half);
        moved_at[half] = port_now();
        moved_last = half;
    }

    pointer_t out = {.buttons = since.buttons};
    int32_t x = pointer_possible(since.x), y = pointer_possible(since.y), right = since.h, towards = -since.v, h = 0, v = 0;
    uint32_t layers = keys.layers | held_layers;
    went_since += abs(x) + abs(y);
    // Whoever moves this much while one waits didn't mean to tap
    if (waits_for & settings->scroll_layers && went_since >= settings->scroll_step) has_scrolled = true;
    wait_for_button(half, keys, &x, &y);
    turn(tuned->angle, &x, &y);
    turn(tuned->angle, &right, &towards);
    // Moving with a button held drags something, also while a layer is on in which it scrolls and which has the button
    if (settings->scroll_layers & layers && !keys.held) {
        add_scrolling(half, BY_LAYER, x, y, settings->scroll_step, &h, &v);
        // Not by a touch, which can be enough for a step when steps are set to be small
        if ((h || v) && went_since >= settings->scroll_step / 2) has_scrolled = true;
    } else {
        int64_t speed = (int64_t)settings->speed * tuning_percent(tuned->speed) * (settings->slow_layers & layers ? 1 : SLOW);
        out.x = pointer_steps(&rest[half].x, x * speed, ONE * PERCENT * PERCENT * SLOW);
        out.y = pointer_steps(&rest[half].y, y * speed, ONE * PERCENT * PERCENT * SLOW);
    }
    add_scrolling(half, BY_FINGERS, right, towards, STEP_PARTS, &h, &v);
    out.h = wheel(h, tuned->flipped);
    out.v = wheel(v, tuned->flipped);
    return out;
}

uint32_t use_held(void) {
    return held_layers;
}

void use_press_button(void) {
    waits_for |= held_layers;
    decided = false;
}

bool use_is_waiting(void) {
    return waits_for;
}

void use_hold(uint8_t layer, bool down) {
    held_layers &= ~(UINT32_C(1) << layer);
    waits_for &= held_layers;
    if (!waits_for) stop_waiting();
    if (!down) return;
    held_layers |= UINT32_C(1) << layer;
    went_since = 0;
    has_scrolled = false;
    forget_scrolling(LHS);
    forget_scrolling(RHS);
}

bool use_has_scrolled(void) {
    return has_scrolled;
}

void use_tune(tune_t what) {
    if (!sensors[moved_last]) moved_last = !moved_last;
    if (sensors[moved_last]) tuning_change(&tuning[moved_last][sensors[moved_last]], what);
}

// See pointer.h.
#include "pointer.h"
#include <stdlib.h>
#include "sensors.h"

#define TAP_MS 60                           // how long a tap holds its button
#define RETRY_MS 1000                       // after a sensor that didn't answer
#define LOOK_MS 4                           // as often as the trackball's sensor looks
#define LOOK_ON_BATTERY_MS 8                // as often as Bluetooth takes something
#define CHECK_MS 2000                       // between two looks whether it still has its settings
#define FOREVER 0xFFFF

typedef enum { STOPPED, STARTING, RUNNING } phase_t;

pointer_t pointer;

static const sensor_driver_t *const drivers[SENSORS] = {&pmw3610_driver, &iqs5xx_driver};
static const pointing_t *settings;
static const sensor_driver_t *driver;
static phase_t phase;
static uint8_t start_step;
static uint32_t due, tapped_at, checked_at;
static int32_t rest_h, rest_v;

int16_t pointer_steps(int32_t *rest, int64_t counts, int32_t step) {
    int64_t all = *rest + counts;
    *rest = all % step;
    return all / step;
}

int32_t pointer_possible(int32_t movement) {
    return movement > FURTHEST ? FURTHEST : movement < -FURTHEST ? -FURTHEST : movement;
}

static void turn(int32_t *x, int32_t *y, uint8_t quarters) {
    while (quarters--) {
        int32_t old_x = *x;
        *x = -*y;
        *y = old_x;
    }
}

static void scroll(int32_t x, int32_t y) {
    pointer.h += pointer_steps(&rest_h, x * STEP_PARTS, settings->scroll_step);
    pointer.v += pointer_steps(&rest_v, y * STEP_PARTS, settings->scroll_step);
}

static uint32_t until_due(void) {
    int32_t left = due - port_now();
    return left > 0 ? left : 0;
}

static void after(uint16_t ms) {
    due = port_now() + ms;
}

static void start(void) {
    pointer.buttons = 0;
    start_step = 0;
    phase = STARTING;
    after(0);
}

void pointer_start(const pointing_t *of) {
    settings = of;
    phase = STOPPED;
    if (!of) return;
    driver = drivers[of->sensor];
    start();
}

static void go_on_starting(void) {
    int16_t wait = driver->start(settings, start_step++);
    if (wait == START_DONE) {
        phase = RUNNING;
        checked_at = port_now();
    }
    if (wait == START_FAILED) start_step = 0;
    after(wait == START_DONE ? 0 : wait == START_FAILED ? RETRY_MS : wait);
}

static void take(motion_t motion) {
    motion.x = pointer_possible(motion.x);
    motion.y = pointer_possible(motion.y);
    turn(&motion.x, &motion.y, settings->turn);
    if (motion.scrolls) scroll(motion.x, -motion.y);
    else pointer.x += motion.x, pointer.y += motion.y;
    if (motion.tapped) {
        pointer.buttons = motion.tapped;
        tapped_at = port_now();
    }
}

bool pointer_has_checks(void) {
    return driver && driver->works;
}

static bool still_works(void) {
    if (!pointer_has_checks() || port_now() - checked_at < CHECK_MS) return true;
    checked_at = port_now();
    return driver->works(settings);
}

static void look(void) {
    motion_t motion = {0};
    after(settings->on_battery ? LOOK_ON_BATTERY_MS : LOOK_MS);
    bool answers = driver->look(settings, &motion);
    if (motion.news) take(motion);
    if (!answers || !still_works()) start();
}

void pointer_task(void) {
    if (phase == STARTING && !until_due()) go_on_starting();
    else if (phase == RUNNING && !until_due()) look();
    if (pointer.buttons && port_now() - tapped_at >= TAP_MS) pointer.buttons = 0;
}

void pointer_sleep(void) {
    if (phase != STOPPED) driver->sleep(phase == RUNNING);          // also one that never answered, or its lines would go on feeding it
    phase = STOPPED;
    pointer.buttons = 0;
}

uint16_t pointer_rest(void) {
    if (phase == STARTING || pointer.buttons) return until_due() < TAP_MS ? until_due() : TAP_MS;
    if (phase == RUNNING && port_read(driver->event_line) == driver->event_level) return until_due();
    return FOREVER;
}

line_t pointer_line(void) {
    return phase == RUNNING ? driver->event_line : LINES;
}

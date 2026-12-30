// See pointer.h.
#include "pointer.h"
#include <stdlib.h>
#include "bay.h"

#define TAP_MS 60                           // how long a tap holds its button
#define RETRY_MS 1000                       // after a sensor that didn't answer
#define LOOK_MS 4                           // as often as the trackball's sensor looks
#define LOOK_ON_BATTERY_MS 8                // as often as Bluetooth takes something
#define CHECK_MS 2000                       // between two looks whether it still has its settings
#define TRIES 10                            // after which it is likely that the bay is empty
#define SELDOM_MS 60000

typedef enum { STOPPED, STARTING, RUNNING } phase_t;

pointer_t pointer;

static const sensor_driver_t *const drivers[SENSORS] = {[PMW3610] = &pmw3610_driver, [IQS5XX] = &iqs5xx_driver};
static const pointing_t *settings;
static const sensor_driver_t *driver;
static phase_t phase;
static uint8_t start_step, tries, turned;
static sensor_t asked;
static uint32_t waits_since, tapped_at, checked_at;
static uint16_t waits_for;                  // ms
static bool waits_for_line;                 // or for this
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

static uint16_t until_due(void) {           // however long ago that was: the clock goes round every 50 days
    uint32_t waited = port_now() - waits_since;
    return waited < waits_for ? waits_for - waited : 0;
}

static void after(uint16_t ms) {
    waits_since = port_now();
    waits_for = ms;
}

static void start(void) {
    pointer.buttons = 0;
    start_step = 0;
    phase = STARTING;
    after(0);
}

static void ask(sensor_t sensor) {
    asked = sensor;
    driver = drivers[sensor];
    settings = &pointing[sensor];
    start();
}

void pointer_start(bool on_rhs) {
    pointer.sensor = NO_SENSOR;
    turned = on_rhs ? 2 : 0;
    tries = 0;
    ask(NO_SENSOR + 1);
}

// One that has answered before is asked again. Otherwise it is the next one's turn.
static void go_on_asking(void) {
    bool all = pointer.sensor || asked == SENSORS - 1;
    if (!pointer.sensor) {
        for (line_t line = 0; line < LINES; line++) port_release(line);
        ask(all ? NO_SENSOR + 1 : asked + 1);
    }
    start_step = 0;
    if (!all) return;
    if (tries < TRIES) tries++;
    after(pointer.sensor || tries < TRIES ? RETRY_MS : SELDOM_MS);
}

static void go_on_starting(void) {
    int16_t wait = driver->start(settings, start_step++);
    if (wait == START_FAILED) {
        go_on_asking();
        return;
    }
    if (wait == START_DONE) {
        phase = RUNNING;
        pointer.sensor = asked;
        checked_at = port_now();
        wait = 0;
    }
    after(wait);
}

static void take(motion_t motion) {
    motion.x = pointer_possible(motion.x);
    motion.y = pointer_possible(motion.y);
    turn(&motion.x, &motion.y, settings->turn + turned);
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
    if (phase == RUNNING && driver->sleep) driver->sleep();
    phase = STOPPED;
    pointer.buttons = 0;
}

uint16_t pointer_rest(void) {
    waits_for_line = phase == RUNNING && port_read(driver->event_line) != driver->event_level;
    if (phase == STOPPED || (waits_for_line && !pointer.buttons)) return FOREVER;
    return until_due();
}

uint8_t pointer_lines(bool high) {
    return waits_for_line && driver->event_level == high ? 1 << driver->event_line : 0;
}

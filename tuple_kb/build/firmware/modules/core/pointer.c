// See pointer.h.
#include "pointer.h"
#include <stdlib.h>
#include "bay.h"
#include "wait.h"

#define TAP_MS 60                           // how long a tap holds its button
#define RETRY_MS 1000                       // after a sensor that didn't answer
#define LOOK_MS 4                           // as often as the trackball's sensor looks
#define LOOK_ON_BATTERY_MS 8                // as often as Bluetooth takes something
#define STILL_MS 50                         // on a battery, one without a line of its own that hasn't moved lately
#define LATELY_MS 1000
#define CHECK_MS 2000                       // between two looks whether it still has its settings
#define TRIES 10                            // after which it is likely that the bay is empty
#define SELDOM_MS 60000

typedef enum { STOPPED, STARTING, RUNNING } phase_t;

pointer_t pointer;

static const sensor_driver_t *const drivers[SENSORS] = {
    [PMW3610] = &pmw3610_driver, [IQS5XX] = &iqs5xx_driver, [AS5600] = &as5600_driver, [OWN] = &own_driver};
static const pointing_t *settings;
static const sensor_driver_t *driver;
static phase_t phase;
static uint8_t start_step, tries, turned, held;
static sensor_t asked, only;
static wait_t next, tap, check, lately;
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

static void start(void) {
    pointer.buttons = held = 0;
    start_step = 0;
    phase = STARTING;
    wait_for(&next, 0);
}

static void ask(sensor_t sensor) {
    asked = sensor;
    driver = drivers[sensor];
    settings = &pointing[sensor];
    start();
}

void pointer_start(sensor_t the_only, bool on_rhs) {
    pointer.sensor = NO_SENSOR;
    only = the_only;
    turned = on_rhs ? 2 : 0;
    tries = 0;
    ask(only ? only : NO_SENSOR + 1);
}

// One that has answered before is asked again. Otherwise it is the next one's turn.
static void go_on_asking(void) {
    bool all = pointer.sensor || only || asked == LAST_ASKED;
    if (!pointer.sensor && !only) {
        for (line_t line = 0; line < LINES; line++) port_release(line);
        ask(all ? NO_SENSOR + 1 : asked + 1);
    }
    start_step = 0;
    if (!all) return;
    if (tries < TRIES) tries++;
    wait_for(&next, pointer.sensor || tries < TRIES ? RETRY_MS : SELDOM_MS);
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
        wait_for(&check, CHECK_MS);
        wait = 0;
    }
    wait_for(&next, wait);
}

static void take(motion_t motion) {
    motion.x = pointer_possible(motion.x);
    motion.y = pointer_possible(motion.y);
    turn(&motion.x, &motion.y, settings->turn + (driver->says_as_seen ? 0 : turned));
    if (motion.scrolls) scroll(motion.x, -motion.y);
    else pointer.x += motion.x, pointer.y += motion.y;
    pointer.h += motion.h;
    pointer.v += motion.v;
    if (motion.tapped) wait_for(&tap, TAP_MS);
    held = motion.held;
    pointer.buttons = motion.tapped | held;
    wait_for(&lately, LATELY_MS);
}

bool pointer_has_checks(void) {
    return driver && driver->works;
}

static bool still_works(void) {
    if (!pointer_has_checks() || wait_left(&check)) return true;
    wait_for(&check, CHECK_MS);
    return driver->works(settings);
}

static void look(void) {
    motion_t motion = {0};
    bool answers = driver->look(settings, &motion);
    if (motion.news) take(motion);
    bool rests = settings->on_battery && driver->event_line == NO_LINE && !wait_left(&lately);
    wait_for(&next, rests ? STILL_MS : settings->on_battery ? LOOK_ON_BATTERY_MS : LOOK_MS);
    if (!answers || !still_works()) start();
}

void pointer_task(void) {
    if (phase == STARTING && !wait_left(&next)) go_on_starting();
    else if (phase == RUNNING && !wait_left(&next)) look();
    if (!wait_left(&tap)) pointer.buttons = held;
}

void pointer_sleep(void) {
    if (phase == RUNNING && driver->sleep) driver->sleep();
    phase = STOPPED;
    pointer.buttons = held = 0;
}

uint16_t pointer_rest(void) {
    waits_for_line = phase == RUNNING && driver->event_line != NO_LINE && port_read(driver->event_line) != driver->event_level;
    if (phase == STOPPED) return FOREVER;
    if (waits_for_line) return pointer.buttons == held ? FOREVER : wait_left(&tap);
    return wait_left(&next);
}

uint8_t pointer_lines(bool high) {
    return waits_for_line && driver->event_level == high ? 1 << driver->event_line : 0;
}

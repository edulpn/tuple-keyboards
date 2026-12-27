// See pointer.h.
#include "pointer.h"
#include <stddef.h>
#include <stdlib.h>
#include "sensors.h"

#define TAP_MS 60                           // how long a tap holds its button
#define RETRY_MS 1000
#define STICK_FULL 512                      // the most an analog axis can lean, of 1023
#define STILL 8                             // percent: leaning less than this is resting
#define REST_MS 500                         // and as long as this at one place is where it rests
#define MOST_PER_LOOK (1000 * COUNT * LOOK_MS / 1000)
#define COUNTS_PER_STEP 50                  // when an axis scrolls: 20 steps a second
#define REMEMBERED_STEPS 4                  // of scrolling, for which way it goes
#define PERCENT 100
#define FURTHEST (2048 * COUNT)             // in one look: no hand is faster, and larger numbers wouldn't fit
#define FOREVER 0xFFFF

typedef enum { STOPPED, STARTING, RUNNING } phase_t;

pointer_t pointer;

static const sensor_driver_t *const drivers[SENSORS] = {NULL, &pmw3610_driver, &iqs5xx_driver, &registers_driver};
static const description_t *description;
static const sensor_driver_t *driver;
static phase_t phase;
static uint8_t start_step, held, tapped, half_turn;
static uint32_t due, tapped_at;
static int32_t rest_x, rest_y, rest_h, rest_v;
static middle_t axis_middle[MAX_AXES];
static bool silent;

int16_t pointer_steps(int32_t *rest, int32_t counts, int32_t step) {
    int32_t all = *rest + counts;
    *rest = all % step;
    return all / step;
}

int16_t pointer_scroll(scroll_t *scroll, bool along, int32_t counts, int32_t step) {
    scroll->went[along] += abs(counts);
    if (scroll->went[0] + scroll->went[1] > REMEMBERED_STEPS * abs(step)) scroll->went[0] /= 2, scroll->went[1] /= 2;
    if (2 * scroll->went[along] >= scroll->went[!along]) return pointer_steps(&scroll->rest[along], counts, step);
    scroll->rest[along] = 0;
    return 0;
}

// The movement in one look of a stick that leans so far, of `full`: when it leans all the way, 1000 counts a second.
static int32_t lean(int32_t deflection, int32_t full) {
    if (!full || abs(deflection) * PERCENT < full * STILL) return 0;
    return deflection * MOST_PER_LOOK / full;
}

void middle_forget(middle_t *middle) {
    *middle = (middle_t){.at = -1000000, .since = port_now()};
}

int32_t middle_lean(middle_t *middle, int32_t value, int32_t full) {
    if (middle->known) return lean(value - middle->at, full);
    if (abs(value - middle->at) * PERCENT > full * STILL / 2) {
        middle->at = value;
        middle->since = port_now();
    }
    middle->known = port_now() - middle->since >= REST_MS;
    return 0;
}

static int32_t possible(int32_t movement) {
    return movement > FURTHEST ? FURTHEST : movement < -FURTHEST ? -FURTHEST : movement;
}

static void turn(int32_t *x, int32_t *y, uint8_t quarters) {
    while (quarters--) {
        int32_t old_x = *x;
        *x = -*y;
        *y = old_x;
    }
}

static void move(int32_t x, int32_t y, uint16_t speed) {
    pointer.x += pointer_steps(&rest_x, x * speed, COUNT * PERCENT);
    pointer.y += pointer_steps(&rest_y, y * speed, COUNT * PERCENT);
}

static void scroll(int32_t x, int32_t y, int32_t step) {
    pointer.h += pointer_steps(&rest_h, x, step * COUNT);
    pointer.v += pointer_steps(&rest_v, y, step * COUNT);
}

static uint32_t until_due(void) {
    int32_t left = due - port_now();
    return left > 0 ? left : 0;
}

static void after(uint16_t ms) {
    due = port_now() + ms;
}

static void start_sensor(void) {
    start_step = 0;
    phase = STARTING;
    after(0);
}

void pointer_start(const description_t *of, bool turned) {
    description = of;
    driver = drivers[of->sensor.kind];
    half_turn = turned ? 2 : 0;
    rest_x = rest_y = rest_h = rest_v = 0;
    silent = false;
    for (uint8_t i = 0; i < MAX_AXES; i++) middle_forget(&axis_middle[i]);
    phase = of->axis_count ? RUNNING : STOPPED;
    after(0);
    if (driver) start_sensor();
}

void pointer_stop(void) {
    phase = STOPPED;
    held = tapped = pointer.buttons = 0;
}

static void go_on_starting(void) {
    int16_t wait = driver->start(&description->sensor, start_step++);
    if (wait == START_DONE) phase = RUNNING, silent = false;
    if (wait == START_FAILED) start_step = 0, silent = true;
    after(wait == START_DONE ? 0 : wait == START_FAILED ? RETRY_MS : wait);
}

static bool look_at_sensor(void) {
    const sensor_t *sensor = &description->sensor;
    motion_t motion = {0};
    bool answers = driver->look(sensor, &motion);
    if (!motion.news) return answers;
    motion.x = possible(motion.x);
    motion.y = possible(motion.y);
    turn(&motion.x, &motion.y, sensor->turn + half_turn);
    if (motion.scrolls) scroll(motion.x, -motion.y, description->scroll_step);
    else move(motion.x, motion.y, sensor->speed);
    held = motion.held;
    if (motion.tapped) {
        tapped = motion.tapped;
        tapped_at = port_now();
    }
    return answers;
}

static void look_at_axes(void) {
    int32_t by[MOVES] = {0};
    for (uint8_t i = 0; i < description->axis_count; i++) {
        const axis_t *axis = &description->axes[i];
        int32_t leaning = middle_lean(&axis_middle[i], port_analog(axis->line), STICK_FULL) * axis->speed / PERCENT;
        by[axis->moves] += axis->reversed ? -leaning : leaning;
    }
    turn(&by[MOVES_X], &by[MOVES_Y], half_turn);
    turn(&by[SCROLLS_X], &by[SCROLLS_Y], half_turn);
    move(by[MOVES_X], by[MOVES_Y], PERCENT);
    scroll(by[SCROLLS_X], -by[SCROLLS_Y], COUNTS_PER_STEP);
}

static void start_again(void) {
    held = tapped = 0;
    start_sensor();
}

static bool look(void) {
    after(LOOK_MS);
    if (description->axis_count) look_at_axes();
    if (!driver || look_at_sensor()) return true;
    start_again();
    return false;
}

bool pointer_task(void) {
    bool answers = true;
    if (phase == STARTING && !until_due()) go_on_starting();
    else if (phase == RUNNING && !until_due()) answers = look();
    if (tapped && port_now() - tapped_at >= TAP_MS) tapped = 0;
    pointer.buttons = held | tapped;
    return answers;
}

void pointer_check(void) {
    if (phase == RUNNING && driver && !driver->works()) start_again();
}

bool pointer_is_starting(void) {
    return phase == STARTING;
}

bool pointer_is_silent(void) {
    return silent;
}

void pointer_sleep(void) {
    if (phase == RUNNING && driver) driver->sleep();
    pointer_stop();
}

static bool has_news(void) {
    return driver->event_line == LINES || port_read(driver->event_line) == driver->event_level;
}

uint16_t pointer_rest(void) {
    if (phase == STARTING || tapped) return until_due() < TAP_MS ? until_due() : TAP_MS;
    if (phase == RUNNING && (description->axis_count || (driver && has_news()))) return until_due();
    return FOREVER;
}

uint8_t pointer_lines(void) {
    return phase == RUNNING && driver && driver->event_line != LINES ? 1 << driver->event_line : 0;
}

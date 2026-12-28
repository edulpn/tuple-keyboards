// Looks after the pointing module on this half. Everything here runs on the system's work queue, one after the other.
// While nothing moves nothing runs, but for a look at the sensor every few seconds while the keyboard is in use: the line on which it says
// that it has news starts it again.
#define DT_DRV_COMPAT tuple_pointing

#include "pointing.h"
#include <zephyr/drivers/gpio.h>
#include <zephyr/init.h>
#include <zephyr/kernel.h>
#include <zmk/event_manager.h>
#include <zmk/events/activity_state_changed.h>

static const struct gpio_dt_spec lines[] = {DT_INST_FOREACH_PROP_ELEM_SEP(0, line_gpios, GPIO_DT_SPEC_GET_BY_IDX, (, ))};
static struct gpio_callback watchers[ARRAY_SIZE(lines)];
static struct k_work_delayable work;
static bool rests, sleeps;                  // nobody has used this half for a while

#define CHECK K_SECONDS(5)                  // whether the sensor is still there: one that hangs doesn't move its line

static bool pass_on(void) {
#if IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)
    return tell_used(DT_INST_PROP(0, on_rhs) ? RHS : LHS, pointer);
#else
    return tell(pointer);
#endif
}

static void ignore(void) {
    for (size_t i = 0; i < ARRAY_SIZE(lines); i++) gpio_pin_interrupt_configure_dt(&lines[i], GPIO_INT_DISABLE);
}

static void changed(const struct device *port, struct gpio_callback *watcher, gpio_port_pins_t pins) {
    ignore();
    k_work_reschedule(&work, K_NO_WAIT);
}

// Waits for a level, and not for an edge: the opposite of the one that was seen, so a change since then isn't lost.
static void watch(line_t line, bool was_high) {
    if (line != LINES) gpio_pin_interrupt_configure(lines[line].port, lines[line].pin, was_high ? GPIO_INT_LEVEL_LOW : GPIO_INT_LEVEL_HIGH);
}

static void run(struct k_work *unused) {
    ignore();
    pointer_task();
    bool told = pass_on();
    line_t line = pointer_line();
    bool high = line != LINES && port_read(line);
    uint16_t rest = pointer_rest();
    if (rest != UINT16_MAX) k_work_reschedule(&work, K_MSEC(MAX(rest, 1)));
    else watch(line, high);
    if (rest == UINT16_MAX && !rests && pointer_has_checks()) k_work_reschedule(&work, CHECK);
    if (!told) k_work_reschedule(&work, AGAIN);
}

static void start(void) {
    pointer_start(pointing[DT_INST_PROP(0, on_rhs) ? RHS : LHS]);
    k_work_reschedule(&work, K_NO_WAIT);
}

static int init(void) {
    k_work_init_delayable(&work, run);
    for (size_t i = 0; i < ARRAY_SIZE(lines); i++) {
        gpio_init_callback(&watchers[i], changed, BIT(lines[i].pin));
        gpio_add_callback(lines[i].port, &watchers[i]);
    }
    start();
    return 0;
}

// Before the controller switches itself off. It then starts from the beginning, unless ZMK changes its mind at the last moment.
static void go_to_sleep(void) {
    sleeps = true;
    k_work_cancel_delayable(&work);
    ignore();
    pointer_sleep();
}

// Coming back from a rest is also when to look whether the sensor has kept its settings.
static int activity_changed(const zmk_event_t *event) {
    enum zmk_activity_state state = as_zmk_activity_state_changed(event)->state;
    rests = state != ZMK_ACTIVITY_ACTIVE;
    if (state == ZMK_ACTIVITY_SLEEP) go_to_sleep();
    if (state == ZMK_ACTIVITY_ACTIVE) {
        if (sleeps) start();
        else k_work_reschedule(&work, K_NO_WAIT);
        sleeps = false;
    }
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(tuple_pointing, activity_changed);
ZMK_SUBSCRIPTION(tuple_pointing, zmk_activity_state_changed);

SYS_INIT(init, APPLICATION, CONFIG_APPLICATION_INIT_PRIORITY);

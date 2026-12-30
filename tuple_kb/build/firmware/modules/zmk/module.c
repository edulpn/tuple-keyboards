// Looks after the module on this half. Everything here runs on the system's work queue, one after the other.
// While nothing moves nothing runs, but for a look at the sensor every few seconds while the keyboard is in use: the line on which it says
// that it has news starts it again.
#define DT_DRV_COMPAT tuple_module

#include "module.h"
#include <zephyr/drivers/gpio.h>
#include <zephyr/init.h>
#include <zephyr/kernel.h>
#include <zmk/event_manager.h>
#include <zmk/events/activity_state_changed.h>
#include <zmk/events/position_state_changed.h>
#include "../core/bay.h"
#include "../core/screen.h"
#include "../core/tuning.h"

static const struct gpio_dt_spec lines[] = {DT_INST_FOREACH_PROP_ELEM_SEP(0, line_gpios, GPIO_DT_SPEC_GET_BY_IDX, (, ))};
static struct gpio_callback watchers[ARRAY_SIZE(lines)];
static struct k_work_delayable work;
static bool rests, sleeps;                  // nobody has used this half for a while

#define ON_RHS DT_INST_PROP(0, on_rhs)
#define FIRST_KEY DT_INST_PROP(0, first_key)
#define CHECK K_SECONDS(5)                  // whether the sensor is still there: one that hangs doesn't move its line

static bool pass_on(void) {
#if IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)
    return tell_used(ON_RHS ? RHS : LHS, pointer);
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

// Waits for a level, and not for an edge, so what has happened already isn't lost
static void watch(uint8_t which, gpio_flags_t level) {
    for (line_t line = 0; line < LINES; line++)
        if (which & BIT(line)) gpio_pin_interrupt_configure(lines[line].port, lines[line].pin, level);
}

static uint8_t read_lines(void) {
    uint8_t high = 0;
    for (line_t line = 0; line < LINES; line++) WRITE_BIT(high, line, port_read(line));
    return high;
}

// To ZMK they are keys like any other, on either half
static void tell_keys(void) {
    static uint16_t told;
    uint16_t now = bay_keys(), changed = now ^ told;
    told = now;
    for (uint8_t key = 0; changed >> key; key++)
        if (changed >> key & 1)
            raise_zmk_position_state_changed((struct zmk_position_state_changed){
                .source = ZMK_POSITION_STATE_CHANGE_SOURCE_LOCAL, .state = now >> key & 1, .position = FIRST_KEY + key,
                .timestamp = k_uptime_get()});
}

static void run(struct k_work *unused) {
    ignore();
    uint8_t were_high = read_lines();       // before anything looks at them, so that no change since then is lost
    bay_task();
    tell_keys();
    tell_knob(bay_turned());
    bool told = pass_on();
    uint16_t rest = bay_rest();
    if (rest != FOREVER) k_work_reschedule(&work, K_MSEC(MAX(rest, 1)));
    else if (!rests && bay_has_checks()) k_work_reschedule(&work, CHECK);
    if (rest == FOREVER) {
        watch(bay_lines(true, were_high), GPIO_INT_LEVEL_HIGH);
        watch(bay_lines(false, were_high), GPIO_INT_LEVEL_LOW);
    }
    if (!told) k_work_reschedule(&work, AGAIN);
}

void module_look(void) {
    if (!sleeps) k_work_reschedule(&work, K_NO_WAIT);
}

static void start(void) {
    bay_start(ON_RHS);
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
    bay_sleep();
    watch(bay_wakes(), GPIO_INT_LEVEL_LOW);
}

// Coming back from a rest is also when to look whether the sensor has kept its settings.
static int activity_changed(const zmk_event_t *event) {
    enum zmk_activity_state state = as_zmk_activity_state_changed(event)->state;
    rests = state != ZMK_ACTIVITY_ACTIVE;
    screen_light(!rests);
    if (state == ZMK_ACTIVITY_SLEEP) go_to_sleep();
    if (state != ZMK_ACTIVITY_SLEEP) {
        bool slept = sleeps;
        sleeps = false;
        if (slept) start();
        else module_look();
    }
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(tuple_module, activity_changed);
ZMK_SUBSCRIPTION(tuple_module, zmk_activity_state_changed);

SYS_INIT(init, APPLICATION, CONFIG_APPLICATION_INIT_PRIORITY);

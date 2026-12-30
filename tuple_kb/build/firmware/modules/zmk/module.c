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
#if !IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)
#include <zmk/events/split_peripheral_status_changed.h>
#endif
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
    if (sleeps) {                           // the others can still wake it
        gpio_pin_interrupt_configure_dt(&lines[watcher - watchers], GPIO_INT_DISABLE);
        return;
    }
    ignore();
    k_work_reschedule(&work, K_NO_WAIT);
}

// Waits for a level, and not for an edge, so what has happened already isn't lost
static void watch(uint8_t which, gpio_flags_t level) {
    for (line_t line = 0; line < LINES; line++)
        if (which & BIT(line)) gpio_pin_interrupt_configure(lines[line].port, lines[line].pin, level);
}

static uint16_t told;                       // keys that are down

// To ZMK they are keys like any other, on either half
static void tell_keys(void) {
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
    bay_task();
    tell_keys();
    for (uint8_t which = 0; which < TURNS; which++) tell_turn(which, bay_turned(which));
    bool all_told = pass_on();
    uint16_t rest = bay_rest();
    if (!IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL) && pointer.buttons) rest = MIN(rest, BUTTON_HELD_MS);
    if (rest != FOREVER) k_work_reschedule(&work, K_MSEC(MAX(rest, 1)));
    else if (!rests && bay_has_checks()) k_work_reschedule(&work, CHECK);
    if (!all_told) k_work_reschedule(&work, AGAIN);
    watch(bay_lines(true), GPIO_INT_LEVEL_HIGH);
    watch(bay_lines(false), GPIO_INT_LEVEL_LOW);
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
    watch(bay_wakes(true), GPIO_INT_LEVEL_HIGH);
    watch(bay_wakes(false), GPIO_INT_LEVEL_LOW);
}

// Coming back from a rest is also when to look whether the sensor has kept its settings.
static int activity_changed(const zmk_event_t *event) {
    enum zmk_activity_state state = as_zmk_activity_state_changed(event)->state;
    rests = state != ZMK_ACTIVITY_ACTIVE;
    bay_light(!rests);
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

#if !IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)

// The other half forgets this one's keys with the link, and hears of a key only when it moves. A switch that is on doesn't, so it is told
// again: twice, as the link may not carry anything yet the first time.
#define TELL_SWITCHES_MS 1000
#define TELL_AGAIN_MS 3000

static bool again;

static void tell_switches(struct k_work *unused);
static K_WORK_DELAYABLE_DEFINE(tell_switches_work, tell_switches);

static void tell_switches(struct k_work *unused) {
    told &= ~bay_switches();
    module_look();
    if (again) k_work_reschedule(&tell_switches_work, K_MSEC(TELL_AGAIN_MS));
    again = false;
}

static int link_changed(const zmk_event_t *event) {
    again = as_zmk_split_peripheral_status_changed(event)->connected;
    if (again) k_work_reschedule(&tell_switches_work, K_MSEC(TELL_SWITCHES_MS));
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(tuple_link, link_changed);
ZMK_SUBSCRIPTION(tuple_link, zmk_split_peripheral_status_changed);

#endif

SYS_INIT(init, APPLICATION, CONFIG_APPLICATION_INIT_PRIORITY);

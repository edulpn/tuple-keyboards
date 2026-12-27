// The keys of a half and of the cartridge in it, as one key matrix for ZMK, whose first columns are the half's own. It also has the
// cartridge looked after: everything here runs on the system's work queue, one after the other.
//
// The rows are driven low, one at a time, and the columns are held high by pull-ups, so a column of a cartridge is never driven. While
// nothing is pressed all rows are low and nothing runs: a pin that changes starts it again.
#define DT_DRV_COMPAT tuple_half

#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/kscan.h>
#include <zephyr/kernel.h>
#include <zephyr/pm/device.h>
#include <zmk/debounce.h>
#include <zmk/event_manager.h>
#include <zmk/events/activity_state_changed.h>
#include "../core/cartridge.h"
#include "../core/knobs.h"
#include "zmk.h"

#define SETTLE_US 10                        // for the pull-ups, after a row has let go of a column
#define SCAN_MS 1                           // between two looks at the keys while one is pressed
#define LOOK_MS_IN_USE 500                  // between two looks for a cartridge
#define LOOK_MS_IDLE 2000

static const struct gpio_dt_spec rows[] = {DT_INST_FOREACH_PROP_ELEM_SEP(0, row_gpios, GPIO_DT_SPEC_GET_BY_IDX, (, ))};
static const struct gpio_dt_spec columns[] = {DT_INST_FOREACH_PROP_ELEM_SEP(0, col_gpios, GPIO_DT_SPEC_GET_BY_IDX, (, ))};
static const struct gpio_dt_spec lines[] = {DT_INST_FOREACH_PROP_ELEM_SEP(0, line_gpios, GPIO_DT_SPEC_GET_BY_IDX, (, ))};
static const struct zmk_debounce_config debounce = {.debounce_press_ms = 5, .debounce_release_ms = 5};

BUILD_ASSERT(ARRAY_SIZE(rows) == MAX_ROWS);

static struct zmk_debounce_state keys[ARRAY_SIZE(rows)][ARRAY_SIZE(columns) + MAX_COLUMNS];
static struct gpio_callback column_watchers[ARRAY_SIZE(columns)], line_watchers[ARRAY_SIZE(lines)];
static kscan_callback_t callback;
static struct k_work_delayable scan;
static uint32_t last_scan;

// ---- waiting for a pin to change

static void ignore(void) {
    for (size_t i = 0; i < ARRAY_SIZE(columns); i++) gpio_pin_interrupt_configure_dt(&columns[i], GPIO_INT_DISABLE);
    for (size_t i = 0; i < ARRAY_SIZE(lines); i++) gpio_pin_interrupt_configure_dt(&lines[i], GPIO_INT_DISABLE);
}

static void changed(const struct device *port, struct gpio_callback *watcher, gpio_port_pins_t pins) {
    ignore();
    k_work_reschedule(&scan, K_NO_WAIT);
}

static uint8_t read_lines(void) {
    uint8_t high = 0;
    for (size_t i = 0; i < ARRAY_SIZE(lines); i++) WRITE_BIT(high, i, gpio_pin_get_raw(lines[i].port, lines[i].pin) > 0);
    return high;
}

// Waits for a level, and not for an edge: the opposite of the one that was seen, so a change since then isn't lost.
static void watch_pin(const struct gpio_dt_spec *pin, bool was_high) {
    gpio_pin_interrupt_configure(pin->port, pin->pin, was_high ? GPIO_INT_LEVEL_LOW : GPIO_INT_LEVEL_HIGH);
}

static void watch(uint8_t cartridge_lines, uint8_t were_high) {
    for (size_t i = 0; i < ARRAY_SIZE(columns); i++) watch_pin(&columns[i], true);
    for (size_t i = 0; i < ARRAY_SIZE(lines); i++)
        if (cartridge_lines & BIT(i)) watch_pin(&lines[i], were_high & BIT(i));
}

static void add_watcher(const struct gpio_dt_spec *pin, struct gpio_callback *watcher) {
    gpio_init_callback(watcher, changed, BIT(pin->pin));
    gpio_add_callback(pin->port, watcher);
}

// ---- the keys

static void drive_rows(bool high) {
    for (size_t i = 0; i < ARRAY_SIZE(rows); i++) gpio_pin_set_raw(rows[i].port, rows[i].pin, high);
}

static uint32_t read_columns(void) {
    uint32_t pressed = cartridge_columns() << ARRAY_SIZE(columns);
    for (size_t i = 0; i < ARRAY_SIZE(columns); i++) WRITE_BIT(pressed, i, gpio_pin_get_raw(columns[i].port, columns[i].pin) == 0);
    return pressed;
}

static uint32_t read_row(size_t row) {
    gpio_pin_set_raw(rows[row].port, rows[row].pin, false);
    k_busy_wait(SETTLE_US);
    uint32_t pressed = read_columns();
    gpio_pin_set_raw(rows[row].port, rows[row].pin, true);
    return pressed;
}

// Whether any key is pressed, or may be.
static bool scan_keys(const struct device *device, int elapsed) {
    bool active = false;
    drive_rows(true);
    k_busy_wait(SETTLE_US);
    for (size_t row = 0; row < ARRAY_SIZE(rows); row++) {
        uint32_t pressed = read_row(row);
        for (size_t column = 0; column < ARRAY_SIZE(keys[row]); column++) {
            struct zmk_debounce_state *key = &keys[row][column];
            zmk_debounce_update(key, pressed & BIT(column), elapsed, &debounce);
            if (zmk_debounce_get_changed(key)) callback(device, row, column, zmk_debounce_is_pressed(key));
            active |= zmk_debounce_is_active(key);
        }
    }
    drive_rows(false);
    k_busy_wait(SETTLE_US);
    return active;
}

static void report_cartridge(void) {
    for (uint8_t knob = 0; knob < MAX_KNOBS; knob++) {
        int8_t detents = knobs_take(knob);
        if (detents) knob_report(knob, detents);
    }
    pointer_report();
    description_report();
}

static void scan_all(struct k_work *work) {
    uint32_t now = k_uptime_get_32();
    uint8_t were_high = read_lines();
    ignore();
    cartridge_task();
    report_cartridge();
    bool active = scan_keys(DEVICE_DT_INST_GET(0), MIN(now - last_scan, SCAN_MS));
    last_scan = now;
    k_work_reschedule(&scan, K_MSEC(active ? SCAN_MS : MAX(cartridge_rest(), SCAN_MS)));
    if (!active) watch(cartridge_lines(), were_high);
}

// ---- what ZMK asks of a key matrix

static int configure(const struct device *device, kscan_callback_t report) {
    callback = report;
    return 0;
}

static int enable(const struct device *device) {
    last_scan = k_uptime_get_32();
    k_work_reschedule(&scan, K_NO_WAIT);
    return 0;
}

static int disable(const struct device *device) {
    k_work_cancel_delayable(&scan);
    ignore();
    return 0;
}

static void set_up_pins(void) {
    for (size_t i = 0; i < ARRAY_SIZE(rows); i++) gpio_pin_configure(rows[i].port, rows[i].pin, GPIO_OUTPUT_LOW);
    for (size_t i = 0; i < ARRAY_SIZE(columns); i++) gpio_pin_configure(columns[i].port, columns[i].pin, GPIO_INPUT | GPIO_PULL_UP);
    cartridge_init(ON_RHS);
}

static int init(const struct device *device) {
    k_work_init_delayable(&scan, scan_all);
    for (size_t i = 0; i < ARRAY_SIZE(columns); i++) add_watcher(&columns[i], &column_watchers[i]);
    for (size_t i = 0; i < ARRAY_SIZE(lines); i++) add_watcher(&lines[i], &line_watchers[i]);
#if IS_ENABLED(CONFIG_PM_DEVICE)
    pm_device_init_suspended(device);
#else
    set_up_pins();
#endif
    return 0;
}

#if IS_ENABLED(CONFIG_PM_DEVICE)
static int change_power(const struct device *device, enum pm_device_action action) {
    switch (action) {
    case PM_DEVICE_ACTION_SUSPEND:
        return disable(device);
    case PM_DEVICE_ACTION_RESUME:
        set_up_pins();
        return 0;
    default:
        return -ENOTSUP;
    }
}
#endif

// Before the controller switches itself off, only the keys may wake it, and it then starts from the beginning.
static void go_to_sleep(void) {
    disable(DEVICE_DT_INST_GET(0));
    cartridge_sleep();
    watch(cartridge_lines(), UINT8_MAX);
}

static int activity_changed(const zmk_event_t *event) {
    switch (as_zmk_activity_state_changed(event)->state) {
    case ZMK_ACTIVITY_SLEEP:
        go_to_sleep();
        break;
    case ZMK_ACTIVITY_IDLE:
        cartridge_look_every(LOOK_MS_IDLE);
        break;
    default:
        cartridge_look_every(LOOK_MS_IN_USE);
        k_work_reschedule(&scan, K_NO_WAIT);
    }
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(tuple_half, activity_changed);
ZMK_SUBSCRIPTION(tuple_half, zmk_activity_state_changed);

static const struct kscan_driver_api api = {.config = configure, .enable_callback = enable, .disable_callback = disable};

PM_DEVICE_DT_INST_DEFINE(0, change_power);
DEVICE_DT_INST_DEFINE(0, init, PM_DEVICE_DT_INST_GET(0), NULL, NULL, POST_KERNEL, CONFIG_KSCAN_INIT_PRIORITY, &api);

// Stands in for Zephyr and ZMK while tests/test_modules.py runs modules/zmk on the computer: as much of them as that code uses. The test
// puts it in place of all their headers. half.c has the functions.
#pragma once
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>

#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define BIT(n) (1u << (n))
#define BIT_MASK(n) (BIT(n) - 1)
#define WRITE_BIT(of, n, on) ((of) = (on) ? (of) | BIT(n) : (of) & ~BIT(n))
#define ARRAY_SIZE(some) (sizeof(some) / sizeof(*(some)))
#define POPCOUNT(bits) __builtin_popcount(bits)
#define NOTHING_HERE _Static_assert(true, "")
#define JOINED_(a, b, c) a##_##b##_##c
#define JOINED(a, b, c) JOINED_(a, b, c)

// The devicetree: the test says ON_THE_RHS, CENTRAL and THEIRS_TOO, for a half with a module, that talks to the computer, and has a second
// module on the other half
#define CONFIG_ZMK_SPLIT_ROLE_CENTRAL CENTRAL
#define IS_ENABLED(what) (what + 0)
#define DT_INST(n, compatible) 0
#define DT_PROP(node, name) PROPERTY_##name(node)
#define DT_INST_PROP(n, name) PROPERTY_##name(n)
#define PROPERTY_on_rhs(n) ON_THE_RHS
#define PROPERTY_first_key(n) 59
#define PROPERTY_modules_from(n) 59
#define PROPERTY_which(n) n
#define DT_DRV_INST(n) "show"
#define DT_HAS_COMPAT_STATUS_OKAY(compatible) THEIRS_TOO
#define DT_INST_FOREACH_PROP_ELEM_SEP(n, name, how, between) {0, 0}, {0, 1}, {0, 2}, {0, 3}, {0, 4}, {0, 5}
#define EVERY_(compatible, define) EVERY_##compatible(define)
#define EVERY(compatible, define) EVERY_(compatible, define)
#define DT_INST_FOREACH_STATUS_OKAY(define) EVERY(DT_DRV_COMPAT, define)
#define EVERY_tuple_behavior_layer_tap(define) define(0)
#define EVERY_tuple_knob(define) define(0) define(1) define(2) define(3) define(4)
#define DT_INST_PHANDLE(n, name) "hold-tap"
#define DT_FOREACH_PROP_ELEM_SEP(node, name, how, between) DT_INST_FOREACH_PROP_ELEM_SEP(0, name, how, between)
#define DT_PHANDLE(node, name) 0
#define DEVICE_DT_NAME(name) name
#define DT_NODELABEL(name) #name
#define ZMK_KEYMAP_LAYERS_LEN 6
#define DEVICE_DT_GET(node) (&others)
#define DEVICE_DT_INST_GET(n) (&tuple_module)
#define DEVICE_DT_INST_DEFINE(n, start, power, data, settings, level, priority, does) \
    const struct device JOINED(device, DT_DRV_COMPAT, n) = {settings, does}

struct device {
    const void *config, *api;
};
extern const struct device tuple_module, others;

// Work, and time in ms
typedef int k_timeout_t;
struct k_work {
    void (*handler)(struct k_work *);
};
struct k_work_delayable {
    struct k_work work;
};
#define K_NO_WAIT 0
#define K_MSEC(ms) (ms)
#define K_SECONDS(s) ((s) * 1000)
#define K_WORK_DELAYABLE_DEFINE(name, does) struct k_work_delayable name = {{does}}
void k_work_init_delayable(struct k_work_delayable *work, void (*handler)(struct k_work *));
#define k_work_delayable_from_work(some) ((struct k_work_delayable *)(some))
void k_work_reschedule(struct k_work_delayable *work, k_timeout_t after);
void k_work_cancel_delayable(struct k_work_delayable *work);
#define SYS_INIT(start, ...) int (*zephyr_starts)(void) = start

// Pins, I2C and the clock
typedef uint32_t gpio_port_pins_t, gpio_flags_t;
#define GPIO_INPUT BIT(16)
#define GPIO_OUTPUT BIT(17)
#define GPIO_HIGH BIT(19)
#define GPIO_OUTPUT_LOW GPIO_OUTPUT
#define GPIO_OUTPUT_HIGH (GPIO_OUTPUT | GPIO_HIGH)
#define GPIO_PULL_UP BIT(4)
#define GPIO_PULL_DOWN BIT(5)
int gpio_pin_configure(const struct device *port, uint8_t pin, uint32_t flags);
int gpio_pin_set_raw(const struct device *port, uint8_t pin, int value);
int gpio_pin_get_raw(const struct device *port, uint8_t pin);
int i2c_write(const struct device *on, const uint8_t *data, uint32_t count, uint16_t address);
int i2c_write_read(const struct device *on, uint16_t address, const void *from, size_t from_count, void *into, size_t count);
void k_busy_wait(uint32_t us);
uint32_t k_uptime_get_32(void);
#define k_uptime_get() ((int64_t)k_uptime_get_32())
#define BUILD_ASSERT(true_) _Static_assert(true_, "")
struct gpio_dt_spec {
    const struct device *port;
    uint8_t pin;
};
struct gpio_callback {
    void (*handler)(const struct device *, struct gpio_callback *, gpio_port_pins_t);
    gpio_port_pins_t pins;
};
#define GPIO_DISCONNECTED 0
enum { GPIO_INT_DISABLE, GPIO_INT_LEVEL_LOW, GPIO_INT_LEVEL_HIGH };
void gpio_init_callback(struct gpio_callback *watcher, void (*handler)(const struct device *, struct gpio_callback *, gpio_port_pins_t),
                        gpio_port_pins_t pins);
void gpio_add_callback(const struct device *port, struct gpio_callback *watcher);
void gpio_pin_interrupt_configure(const struct device *port, uint8_t pin, int when);
#define gpio_pin_interrupt_configure_dt(line, when) gpio_pin_interrupt_configure((line)->port, (line)->pin, when)

// Input devices, by the numbers of Linux
enum { INPUT_EV_KEY = 1, INPUT_EV_REL = 2, INPUT_BTN_0 = 0x100, INPUT_REL_X = 0, INPUT_REL_Y = 1, INPUT_REL_HWHEEL = 6, INPUT_REL_WHEEL = 8,
       INPUT_REL_MISC = 9 };
struct input_event {
    uint8_t type, sync;
    uint16_t code;
    int32_t value;
};
int input_report(const struct device *from, uint8_t type, uint16_t code, int32_t value, bool sync, k_timeout_t patience);
#define input_report_rel(from, code, value, sync, patience) input_report(from, INPUT_EV_REL, code, value, sync, patience)
#define INPUT_CALLBACK_DEFINE(of, receives, unused) \
    void (*input_##receives)(struct input_event *, void *) = receives; \
    const struct device *const input_##receives##_from = of

// Events
typedef struct {
    int about;
} zmk_event_t;
enum zmk_activity_state { ZMK_ACTIVITY_ACTIVE, ZMK_ACTIVITY_IDLE, ZMK_ACTIVITY_SLEEP };
enum zmk_activity_state zmk_activity_get_state(void);
struct zmk_activity_state_changed {
    enum zmk_activity_state state;
};
struct zmk_layer_state_changed {
    uint8_t layer;
    bool state;
};
struct zmk_split_peripheral_status_changed {
    bool connected;
};
#define as_zmk_split_peripheral_status_changed(event) ((const struct zmk_split_peripheral_status_changed *)(event))
struct zmk_keycode_state_changed {
    uint16_t usage_page;
    uint32_t keycode;
    bool state;
};
#define ZMK_POSITION_STATE_CHANGE_SOURCE_LOCAL UINT8_MAX
struct zmk_position_state_changed {
    uint32_t position;
    bool state;
    uint8_t source;
    int64_t timestamp;
};
int raise_zmk_position_state_changed(struct zmk_position_state_changed event);
#define as_zmk_position_state_changed(event) ((const struct zmk_position_state_changed *)(event))
#define as_zmk_activity_state_changed(event) ((const struct zmk_activity_state_changed *)(event))
#define as_zmk_keycode_state_changed(event) ((const struct zmk_keycode_state_changed *)(event))
#define ZMK_EV_EVENT_BUBBLE 0
#define ZMK_LISTENER(name, hears) static int (*const name##_hears)(const zmk_event_t *) = hears
#define ZMK_SUBSCRIPTION(name, event) int (*name##_hears_##event)(const zmk_event_t *) = name##_hears

// What the computer is told
#define HID_USAGE_KEY 7
bool is_mod(uint16_t page, uint32_t key);
uint32_t zmk_keymap_layer_state(void);
struct zmk_hid_mouse_report {
    struct {
        uint8_t buttons;
    } body;
};
struct zmk_hid_mouse_report *zmk_hid_get_mouse_report(void);

typedef uint8_t zmk_hid_indicators_t;
zmk_hid_indicators_t zmk_hid_indicators_get_current_profile(void);
uint8_t zmk_keymap_highest_layer_active(void);

// Sensors
struct sensor_value {
    int32_t val1, val2;
};
enum sensor_channel { SENSOR_CHAN_ROTATION = 1 };
struct sensor_trigger {
    enum sensor_channel chan;
};
typedef void (*sensor_trigger_handler_t)(const struct device *, const struct sensor_trigger *);
struct sensor_driver_api {
    int (*trigger_set)(const struct device *, const struct sensor_trigger *, sensor_trigger_handler_t);
    int (*sample_fetch)(const struct device *, enum sensor_channel);
    int (*channel_get)(const struct device *, enum sensor_channel, struct sensor_value *);
};

// Settings
typedef ssize_t (*settings_read_cb)(void *from, void *into, size_t length);
int settings_save_one(const char *name, const void *value, size_t length);
bool settings_name_steq(const char *name, const char *wanted, const char **next);
#define SETTINGS_STATIC_HANDLER_DEFINE(name, under, get, set, commit, export) \
    int (*settings_restore)(const char *, size_t, settings_read_cb, void *) = set

// Behaviors
#define ZMK_BEHAVIOR_OPAQUE 0
struct zmk_behavior_binding {
    const char *behavior_dev;
    uint32_t param1, param2;
};
struct zmk_behavior_binding_event {
    uint32_t position;
    int64_t timestamp;
};
typedef int (*behavior_does_t)(struct zmk_behavior_binding *, struct zmk_behavior_binding_event);
struct behavior_driver_api {
    behavior_does_t binding_pressed, binding_released;
};
const struct device *zmk_behavior_get_binding(const char *name);
const struct zmk_behavior_binding *zmk_keymap_get_layer_binding_at_idx(uint8_t layer, uint16_t key);
int zmk_behavior_invoke_binding(const struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event, bool pressed);
int zmk_split_central_invoke_behavior(uint8_t half, struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event, bool pressed);
#define BEHAVIOR_DT_INST_DEFINE(n, start, power, data, settings, level, priority, does) \
    const struct device JOINED(behavior, DT_DRV_COMPAT, n) = {settings, does}

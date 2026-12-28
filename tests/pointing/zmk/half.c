// A half under ZMK, with a simulated module: from its sensor to the input events that it reports. One command per line on stdin:
//   run MS             lets time pass         move X Y         the ball                    pad ONE TWO FINGERS X Y     the trackpad
//   sleep, awake, idle what ZMK says          layers BITS      that are on                 button BUTTONS   keys have them down
//   type PAGE KEY      a key goes down        tune N           a key for the pointer       fed              see bench.h
//   down, up           a key that is layer 3 while it is held. `up` says whether ZMK took it for a tap
//   wheel UP           a knob's click        full 0|1      the queue for events     power, get AT    see bench.c
//   theirs TYPE CODE VALUE SYNC               an event from the other half                 again            starts anew, with what was stored
//   runs               how often our code ran since the last time
// It says TYPE CODE VALUE SYNC of every event that it reports.
#include <stdio.h>
#include "bench.h"
#include "core/tuning.h"
#include "zmk.h"

#define TAPPING_TERM 200
#define HELD_LAYER 3

extern int (*zephyr_starts)(void), (*tuple_pointing_hears_zmk_activity_state_changed)(const zmk_event_t *);

// ---- work

static struct { struct k_work *work; uint32_t due; } waiting[8];

static void wait_for(struct k_work *work, uint32_t due) {
    for (size_t i = 0; i < ARRAY_SIZE(waiting); i++)
        if (!waiting[i].work) {
            waiting[i].work = work, waiting[i].due = due;
            return;
        }
    stop("too much work");
}

static bool forget(struct k_work *work) {
    for (size_t i = 0; i < ARRAY_SIZE(waiting); i++)
        if (waiting[i].work == work) return waiting[i].work = NULL, true;
    return false;
}

void k_work_init_delayable(struct k_work_delayable *work, void (*handler)(struct k_work *)) { work->work.handler = handler; }
void k_work_cancel_delayable(struct k_work_delayable *work) { forget(&work->work); }

void k_work_reschedule(struct k_work_delayable *work, k_timeout_t after) {
    forget(&work->work);
    wait_for(&work->work, k_uptime_get_32() + after);
}

// ---- pins

static struct gpio_callback *watchers[LINES];
static int when[LINES];

void gpio_init_callback(struct gpio_callback *watcher, void (*handler)(const struct device *, struct gpio_callback *, gpio_port_pins_t),
                        gpio_port_pins_t pins) {
    *watcher = (struct gpio_callback){handler, pins};
}

void gpio_add_callback(const struct device *port, struct gpio_callback *watcher) {
    watchers[__builtin_ctz(watcher->pins)] = watcher;
}

void gpio_pin_interrupt_configure(const struct device *port, uint8_t pin, int level) { when[pin] = level; }

static void look_at_pins(void) {
    for (int i = 0; i < LINES; i++)
        if (when[i] && module_reads(i) == (when[i] == GPIO_INT_LEVEL_HIGH)) watchers[i]->handler(NULL, watchers[i], BIT(i));
}

static int runs;

static void run(int ms) {
    for (long long end = now + ms * 1000000LL; now < end; now += 1000000) {
        look_at_pins();
        for (size_t i = 0; i < ARRAY_SIZE(waiting); i++) {
            struct k_work *work = waiting[i].work;
            if (!work || (int32_t)(waiting[i].due - k_uptime_get_32()) > 0) continue;
            waiting[i].work = NULL;
            work->handler(work);
            runs++;
        }
    }
}

int gpio_pin_configure(const struct device *port, uint8_t pin, uint32_t flags) {
    if (flags & GPIO_OUTPUT) module_output(pin, flags & GPIO_HIGH);
    else if (flags & GPIO_PULL_UP) module_input_high(pin);
    else module_input(pin);
    return !(flags & (GPIO_INPUT | GPIO_OUTPUT));
}

int gpio_pin_set_raw(const struct device *port, uint8_t pin, int value) { return module_write(pin, value), 0; }
int gpio_pin_get_raw(const struct device *port, uint8_t pin) { return module_reads(pin); }

// ---- I2C and the clock

int i2c_write(const struct device *on, const uint8_t *data, uint32_t count, uint16_t address) {
    return module_i2c_write(address, data, count) ? 0 : -EIO;
}

int i2c_write_read(const struct device *on, uint16_t address, const void *from, size_t from_count, void *into, size_t count) {
    return module_i2c_read(address, from, from_count, into, count) ? 0 : -EIO;
}

void k_busy_wait(uint32_t us) { module_waits(us); }
uint32_t k_uptime_get_32(void) { return now / 1000000; }

// ---- what it reports

static bool full;                           // Zephyr's queue, which nobody waits for on the work queue

int input_report(const struct device *from, uint8_t type, uint16_t code, int32_t value, bool sync, k_timeout_t patience) {
    if (full) return -ENOMSG;
    printf("%d %d %d %d\n", type, code, value, sync);
    return 0;
}

#if CENTRAL

extern int (*tuple_typing_hears_zmk_keycode_state_changed)(const zmk_event_t *);
extern int (*settings_restore)(const char *, size_t, settings_read_cb, void *);
extern const struct device behavior_tuple_behavior_tune_0, behavior_tuple_behavior_layer_tap_0,
    behavior_tuple_behavior_wheel_0;

static uint32_t layers = 1, stored;
static struct zmk_hid_mouse_report mouse;
static bool was_stored;
static int64_t down_at;

uint32_t zmk_keymap_layer_state(void) { return layers; }
struct zmk_hid_mouse_report *zmk_hid_get_mouse_report(void) { return &mouse; }
bool is_mod(uint16_t page, uint32_t key) { return page == HID_USAGE_KEY && key >= 0xE0 && key <= 0xE7; }

int settings_save_one(const char *name, const void *value, size_t length) {
    if (strcmp(name, "tuple/tuning") || length != sizeof(stored)) stop("stored somewhere else");
    memcpy(&stored, value, length);
    was_stored = true;
    return 0;
}

bool settings_name_steq(const char *name, const char *wanted, const char **next) { return !strcmp(name, wanted) && !next; }

static ssize_t read_stored(void *from, void *into, size_t length) {
    memcpy(into, &stored, length);
    return length;
}

const struct device *zmk_behavior_get_binding(const char *name) {
    return strcmp(name, "layer-tap") ? NULL : &behavior_tuple_behavior_layer_tap_0;
}

// ZMK's own hold-tap: by the time between the two events. What it makes of them is the same as its `behavior_hold_tap.c` does.
int zmk_behavior_invoke_binding(const struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event, bool pressed) {
    if (strcmp(binding->behavior_dev, "hold-tap") || binding->param1 != HELD_LAYER || binding->param2 != 40) stop("not the key it was");
    if (pressed) down_at = event.timestamp;
    else printf("%d\n", event.timestamp <= down_at + TAPPING_TERM);
    return 0;
}

static void use_key(const struct device *of, uint32_t one, uint32_t two, bool down) {
    const struct behavior_driver_api *does = of->api;
    struct zmk_behavior_binding binding = {"layer-tap", one, two};
    (down ? does->binding_pressed : does->binding_released)(&binding, (struct zmk_behavior_binding_event){k_uptime_get_32()});
}

#if THEIRS_TOO
extern void (*split_receives)(struct input_event *, void *);
#endif

static bool acts(const char *what) {
    int a, b, c, d;
    if (!strcmp(what, "layers") && scanf("%d", &a)) layers = a;
    else if (!strcmp(what, "button") && scanf("%d", &a)) mouse.body.buttons = a;
    else if (!strcmp(what, "type") && scanf("%i %i", &a, &b) == 2)
        tuple_typing_hears_zmk_keycode_state_changed((const zmk_event_t *)&(struct zmk_keycode_state_changed){a, b, true});
    else if (!strcmp(what, "tune") && scanf("%d", &a)) use_key(&behavior_tuple_behavior_tune_0, a, 0, true);
    else if (!strcmp(what, "wheel") && scanf("%d", &a)) use_key(&behavior_tuple_behavior_wheel_0, a, 0, true);
    else if (!strcmp(what, "down") || !strcmp(what, "up")) use_key(&behavior_tuple_behavior_layer_tap_0, HELD_LAYER, 40, what[0] == 'd');
    else if (!strcmp(what, "again")) {
        tuning_unpack(0);
        if (was_stored) settings_restore("tuning", sizeof(stored), read_stored, NULL);
    }
#if THEIRS_TOO
    else if (!strcmp(what, "theirs") && scanf("%d %d %d %d", &a, &b, &c, &d) == 4)
        split_receives(&(struct input_event){a, d, b, c}, NULL);
#endif
    else return false;
    (void)c, (void)d;
    return true;
}

#else

static bool acts(const char *what) { return !what; }

#endif

static void becomes(enum zmk_activity_state state) {
    tuple_pointing_hears_zmk_activity_state_changed((const zmk_event_t *)&(struct zmk_activity_state_changed){state});
}

int main(void) {
    char what[16];
    int a, b, c, x, y;
    module_in(pointing[ON_RHS ? RHS : LHS]);
    zephyr_starts();
    while (scanf("%15s", what) == 1) {
        if (!strcmp(what, "run") && scanf("%d", &a)) run(a);
        else if (!strcmp(what, "move") && scanf("%d %d", &a, &b) == 2) ball_moves(a, b);
        else if (!strcmp(what, "pad") && scanf("%d %d %d %d %d", &a, &b, &c, &x, &y) == 5) pad_says(a, b, c, x, y);
        else if (!strcmp(what, "sleep")) becomes(ZMK_ACTIVITY_SLEEP);
        else if (!strcmp(what, "awake")) becomes(ZMK_ACTIVITY_ACTIVE);
        else if (!strcmp(what, "idle")) becomes(ZMK_ACTIVITY_IDLE);
        else if (!strcmp(what, "runs")) printf("%d\n", runs), runs = 0;
        else if (!strcmp(what, "power")) module_loses_power();
        else if (!strcmp(what, "get") && scanf("%i", &a)) printf("%d\n", module_register(a));
        else if (!strcmp(what, "full") && scanf("%d", &a)) full = a;
        else if (!strcmp(what, "fed")) printf("%d\n", module_fed());
        else if (!acts(what)) stop(what);
    }
    return 0;
}

// A half under ZMK, with a simulated module: from its sensor to the input events that it reports. One command per line on stdin:
//   run MS             lets time pass         move X Y         the ball                    pad ONE TWO FINGERS X Y     the trackpad
//   sleep, awake, idle what ZMK says          layers BITS      that are on                 button BUTTONS   keys have them down
//   type PAGE KEY      a key goes down        tune N           a key for the pointer       fed              see bench.h
//   down, up           a key that is layer 3 while it is held. `up` says whether ZMK took it for a tap
//   wheel UP           a knob's click        full 0|1      the queue for events, for what our code reports     power, get AT    see bench.c
//   busy 0|1           the radio: a report takes 100 ms to be gone, and from the half without the computer nothing goes
//   click 0|1          ZMK's own mouse key        inside KEY 0|1            another key goes up or down: see `keymap`
//   theirs TYPE CODE VALUE SYNC               an event from the other half                 again            starts anew, with what was stored
//   plug, unplug       the module            mute 0|1         its chip            floats           see bench.h
//   runs               how often our code ran since the last time
//   press LINE, release LINE     a key of the module         turn N           its knob, by changes of the contacts
//   caps 0|1           the computer's light for it. `layers` and this tell the screens         screen           see oled.c
//   told N             what the other half says that the screen shows
//   off N              another key for layer N is let go of        on      which layers are
//   link 0|1           to the half with the computer
// It says TYPE CODE VALUE SYNC of every event as it is sent, `key POSITION DOWN`, `clicks N` of the knob and `other N`, which is what the
// other half's screen is to show.
#include <stdio.h>
#include "bench.h"
#include "core/tuning.h"
#include "zmk.h"

#define TAPPING_TERM 400
#define HELD_LAYER 3

extern int (*zephyr_starts)(void), (*tuple_module_hears_zmk_activity_state_changed)(const zmk_event_t *);

// ---- work

static struct { struct k_work *work; uint32_t due; } waiting[8];
static bool asleep;
static enum zmk_activity_state activity;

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

static int runs;

static void work_on(void) {
    for (size_t i = 0; i < ARRAY_SIZE(waiting); i++) {
        struct k_work *work = waiting[i].work;
        if (!work || (int32_t)(waiting[i].due - k_uptime_get_32()) > 0) continue;
        waiting[i].work = NULL;
        work->handler(work);
        runs++;
    }
}

// ---- input events

#define QUEUE 128                           // CONFIG_INPUT_QUEUE_MAX_MSGS

const struct device tuple_module, mouse_keys, others;
extern void (*input_arrives)(struct input_event *, void *);
extern const struct device *const input_arrives_from;

static struct { const struct device *from; struct input_event event; } queue[QUEUE];
static uint32_t first, end, gone_at;
static bool full, busy;

static bool put(const struct device *from, struct input_event event) {
    if (end - first == QUEUE) return false;
    int ours = 0;
    for (uint32_t i = first; i != end; i++) ours += queue[i % QUEUE].from == &tuple_module && queue[i % QUEUE].event.type == INPUT_EV_REL;
    if (from == &tuple_module && event.type == INPUT_EV_REL && ours > 4) stop("movement doesn't wait for its turn");
    queue[end % QUEUE].from = from;
    queue[end++ % QUEUE].event = event;
    return true;
}

// On the work queue nobody waits for room
int input_report(const struct device *from, uint8_t type, uint16_t code, int32_t value, bool sync, k_timeout_t patience) {
    return !full && put(from == &others ? &mouse_keys : from, (struct input_event){type, sync, code, value}) ? 0 : -ENOMSG;
}

#if THEIRS_TOO
extern void (*input_receive)(struct input_event *, void *);
extern const struct device *const input_receive_from;
#endif

static void says(struct input_event event) {
    printf("%d %d %d %d\n", event.type, event.code, event.value, event.sync);
    if (event.sync) gone_at = k_uptime_get_32() + 100;
}

#if CENTRAL
// ZMK waits for room for each report. The other half's events only go to our code
static void send(struct input_event event) { says(event); }
static bool waits(void) { return busy && (int32_t)(k_uptime_get_32() - gone_at) < 0; }
static void radio_goes_on(void) {}
#else
// ZMK has a queue for the radio, waits for nothing, and throws the oldest away
#define RADIO_QUEUE 128                     // CONFIG_ZMK_INPUT_SPLIT_MSG_QUEUE_SIZE
static struct input_event radio[RADIO_QUEUE];
static uint32_t radio_first, radio_end;
static void send(struct input_event event) {
    if (radio_end - radio_first == RADIO_QUEUE) radio_first++;
    radio[radio_end++ % RADIO_QUEUE] = event;
}
static bool waits(void) { return false; }
static void radio_goes_on(void) {
    while (!busy && radio_first != radio_end) says(radio[radio_first++ % RADIO_QUEUE]);
}
#endif

// Zephyr's thread for them
static void hand_out(void) {
    while (first != end && !waits()) {
        const struct device *from = queue[first % QUEUE].from;
        struct input_event event = queue[first++ % QUEUE].event;
        if (from == input_arrives_from) input_arrives(&event, NULL);
#if THEIRS_TOO
        if (from == input_receive_from) input_receive(&event, NULL), work_on();         // the work queue comes before this thread
#endif
        if (from != &others) send(event);
    }
    radio_goes_on();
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
        if (when[i] && module_reads(i) == (when[i] == GPIO_INT_LEVEL_HIGH)) {
            watchers[i]->handler(NULL, watchers[i], BIT(i));
            if (asleep) puts("woken");
        }
}

static void run(int ms) {
    for (long long end = now + ms * 1000000LL; now < end; now += 1000000) {
        module_goes_on();
        look_at_pins();
        work_on();
        hand_out();
    }
}

int gpio_pin_configure(const struct device *port, uint8_t pin, uint32_t flags) {
    if (flags & GPIO_OUTPUT) module_output(pin, flags & GPIO_HIGH);
    else if (flags & GPIO_PULL_UP) module_input_high(pin);
    else if (flags & GPIO_PULL_DOWN) module_input_low(pin);
    else if (flags == GPIO_DISCONNECTED) module_release(pin);
    else module_input(pin);
    return 0;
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

// ---- the module's keys and knob, and the screens

extern const struct device device_tuple_knob_0, device_tuple_knob_1, device_tuple_knob_2, device_tuple_knob_3, device_tuple_knob_4;
static const struct device *const knobs[] = {&device_tuple_knob_0, &device_tuple_knob_1, &device_tuple_knob_2, &device_tuple_knob_3,
                                             &device_tuple_knob_4};
extern const struct device behavior_tuple_behavior_show_0;
static const struct sensor_trigger any = {SENSOR_CHAN_ROTATION};

#if CENTRAL
static void keymap_hears(struct zmk_position_state_changed event);
#else
static void keymap_hears(struct zmk_position_state_changed event) {}
#endif

int raise_zmk_position_state_changed(struct zmk_position_state_changed event) {
    if (event.source != ZMK_POSITION_STATE_CHANGE_SOURCE_LOCAL || event.timestamp != k_uptime_get()) stop("not a key of this half");
    printf("key %d %d\n", (int)event.position, event.state);
    keymap_hears(event);
    return 0;
}

static void turned(const struct device *knob, const struct sensor_trigger *trigger) {
    const struct sensor_driver_api *knob_does = knob->api;
    struct sensor_value degrees;
    if (trigger != &any || knob_does->sample_fetch(knob, trigger->chan)) stop("not the knob");
    knob_does->channel_get(knob, SENSOR_CHAN_ROTATION, &degrees);
    for (size_t i = 0; i < ARRAY_SIZE(knobs); i++)
        if (knob == knobs[i]) printf(i ? "clicks %d of %d\n" : "clicks %d\n", degrees.val1, (int)i);
}

static void show(uint32_t what) {
    const struct behavior_driver_api *does = behavior_tuple_behavior_show_0.api;
    struct zmk_behavior_binding binding = {"show", what, 0};
    does->binding_pressed(&binding, (struct zmk_behavior_binding_event){.timestamp = 0});
}

#if CENTRAL

extern int (*tuple_show_hears_zmk_layer_state_changed)(const zmk_event_t *), (*tuple_show_hears_zmk_activity_state_changed)(const zmk_event_t *);
static bool caps;

int zmk_split_central_invoke_behavior(uint8_t half, struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event, bool pressed) {
    if (half || strcmp(binding->behavior_dev, "show") || !pressed) stop("not what the other half knows");
    printf("other %d\n", (int)binding->param1);
    return 0;
}

zmk_hid_indicators_t zmk_hid_indicators_get_current_profile(void) { return caps << 1 | 1; }

extern int (*tuple_typing_hears_zmk_keycode_state_changed)(const zmk_event_t *), (*tuple_hold_hears_zmk_position_state_changed)(const zmk_event_t *);
extern int (*settings_restore)(const char *, size_t, settings_read_cb, void *);
extern const struct device behavior_tuple_behavior_tune_0, behavior_tuple_behavior_layer_tap_0,
    behavior_tuple_behavior_wheel_0;

static uint32_t layers = 1;
static uint16_t stored[TUNING_SIZE];
static struct zmk_hid_mouse_report mouse;
static bool was_stored;
static int64_t down_at;

uint32_t zmk_keymap_layer_state(void) { return layers; }
uint8_t zmk_keymap_highest_layer_active(void) { return 31 - __builtin_clz(layers); }

// Three keys: a letter that is a button in the layer that scrolls, a letter, and a button. The other layers have none of their own
#define KEYS(one, two, three) {{one, 0, 0}, {two, 0, 0}, {three, 0, 0}}
static const struct zmk_behavior_binding keymap[][3] = {KEYS("kp", "kp", "mkp"), KEYS("trans", "trans", "trans"), KEYS("mkp", "trans", "trans")};
const struct zmk_behavior_binding *zmk_keymap_get_layer_binding_at_idx(uint8_t layer, uint16_t key) {
    static const struct zmk_behavior_binding switches[] = {{"mo", 2, 0}, {"mo", 1, 0}, {"mo", 4, 0}, {"mo", 5, 0}}, none = {"trans", 0, 0};
    if (key >= SWITCHES_FROM && key < SWITCHES_FROM + 4) return layer ? &none : &switches[key - SWITCHES_FROM];
    if (key >= 59) return &none;
    return &keymap[layer == HELD_LAYER ? 2 : layer > 0][key];
}
struct zmk_hid_mouse_report *zmk_hid_get_mouse_report(void) { return &mouse; }
bool is_mod(uint16_t page, uint32_t key) { return page == HID_USAGE_KEY && key >= 0xE0 && key <= 0xE7; }

int settings_save_one(const char *name, const void *value, size_t length) {
    if (strcmp(name, "tuple/tuning") || length != sizeof(stored)) stop("stored somewhere else");
    memcpy(stored, value, length);
    was_stored = true;
    return 0;
}

bool settings_name_steq(const char *name, const char *wanted, const char **next) { return !strcmp(name, wanted) && !next; }

static ssize_t read_stored(void *from, void *into, size_t length) {
    memcpy(into, stored, length);
    return length;
}

const struct device *zmk_behavior_get_binding(const char *name) {
    return strcmp(name, "layer-tap") ? NULL : &behavior_tuple_behavior_layer_tap_0;
}

// ZMK's own hold-tap: by the time between the two events. What it makes of them is the same as its `behavior_hold_tap.c` does.
extern int (*tuple_stay_hears_zmk_position_state_changed)(const zmk_event_t *), (*tuple_stay_layers_hears_zmk_layer_state_changed)(const zmk_event_t *);

static void layer_is(uint8_t layer, bool on) {
    if ((layers >> layer & 1) == on) return;
    WRITE_BIT(layers, layer, on);
    tuple_stay_layers_hears_zmk_layer_state_changed((const zmk_event_t *)&(struct zmk_layer_state_changed){layer, on});
}

// ZMK's keymap, which may well come before our listener
static void keymap_hears(struct zmk_position_state_changed event) {
    const struct zmk_behavior_binding *does = zmk_keymap_get_layer_binding_at_idx(0, event.position);
    if (!strcmp(does->behavior_dev, "mo")) layer_is(does->param1, event.state);
    tuple_stay_hears_zmk_position_state_changed((const zmk_event_t *)&event);
}

int zmk_behavior_invoke_binding(const struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event, bool pressed) {
    if (!strcmp(binding->behavior_dev, "mo") && pressed) return layer_is(binding->param1, true), 0;
    if (strcmp(binding->behavior_dev, "hold-tap") || binding->param1 != HELD_LAYER || binding->param2 != 40) stop("not the key it was");
    if (pressed) down_at = event.timestamp;
    else printf("%d\n", event.timestamp <= down_at + TAPPING_TERM);
    return 0;
}

static void use_key(const struct device *of, uint32_t one, uint32_t two, bool down) {
    const struct behavior_driver_api *does = of->api;
    struct zmk_behavior_binding binding = {"layer-tap", one, two};
    (down ? does->binding_pressed : does->binding_released)(&binding, (struct zmk_behavior_binding_event){.timestamp = k_uptime_get_32()});
}

static bool acts(const char *what) {
    int a, b, c, d;
    if (!strcmp(what, "layers") && scanf("%d", &a)) layers = a, tuple_show_hears_zmk_layer_state_changed(NULL);
    else if (!strcmp(what, "caps") && scanf("%d", &a)) caps = a, tuple_show_hears_zmk_layer_state_changed(NULL);
    else if (!strcmp(what, "off") && scanf("%d", &a)) layer_is(a, false);
    else if (!strcmp(what, "on")) printf("%d\n", (int)layers);
    else if (!strcmp(what, "button") && scanf("%d", &a)) mouse.body.buttons = a;
    else if (!strcmp(what, "type") && scanf("%i %i", &a, &b) == 2)
        tuple_typing_hears_zmk_keycode_state_changed((const zmk_event_t *)&(struct zmk_keycode_state_changed){a, b, true});
    else if (!strcmp(what, "inside") && scanf("%d %d", &a, &b) == 2)
        tuple_hold_hears_zmk_position_state_changed((const zmk_event_t *)&(struct zmk_position_state_changed){.position = a, .state = b});
    else if (!strcmp(what, "tune") && scanf("%d", &a)) use_key(&behavior_tuple_behavior_tune_0, a, 0, true);
    else if (!strcmp(what, "wheel") && scanf("%d", &a)) use_key(&behavior_tuple_behavior_wheel_0, a, 0, true);
    else if (!strcmp(what, "down") || !strcmp(what, "up")) use_key(&behavior_tuple_behavior_layer_tap_0, HELD_LAYER, 40, what[0] == 'd');
    else if (!strcmp(what, "again")) {
        tuning_unpack((uint16_t[TUNING_SIZE]){0});
        if (was_stored) settings_restore("tuning", sizeof(stored), read_stored, NULL);
    }
#if THEIRS_TOO
    else if (!strcmp(what, "theirs") && scanf("%d %d %d %d", &a, &b, &c, &d) == 4)
        put(&others, (struct input_event){a, d, b, c});
#endif
    else return false;
    (void)c, (void)d;
    return true;
}

#else

extern int (*tuple_link_hears_zmk_split_peripheral_status_changed)(const zmk_event_t *);

static bool acts(const char *what) {
    int a;
    if (strcmp(what, "link") || !scanf("%d", &a)) return false;
    tuple_link_hears_zmk_split_peripheral_status_changed((const zmk_event_t *)&(struct zmk_split_peripheral_status_changed){a});
    return true;
}

#endif

enum zmk_activity_state zmk_activity_get_state(void) { return activity; }

static void becomes(enum zmk_activity_state state) {
    asleep = state == ZMK_ACTIVITY_SLEEP;
    activity = state;
#if CENTRAL
    tuple_show_hears_zmk_activity_state_changed(NULL);
#endif
    tuple_module_hears_zmk_activity_state_changed((const zmk_event_t *)&(struct zmk_activity_state_changed){state});
}

int main(int count, char **arguments) {
    char what[16];
    int a, b, c, x, y;
    if (count != 2) return 2;
    module_in(arguments[1]);
    for (size_t i = 0; i < ARRAY_SIZE(knobs); i++)
        ((const struct sensor_driver_api *)knobs[i]->api)->trigger_set(knobs[i], &any, turned);
    zephyr_starts();
    while (scanf("%15s", what) == 1) {
        if (!strcmp(what, "run") && scanf("%d", &a)) run(a);
        else if (!strcmp(what, "move") && scanf("%d %d", &a, &b) == 2) ball_moves(a, b);
        else if (!strcmp(what, "pad") && scanf("%d %d %d %d %d", &a, &b, &c, &x, &y) == 5) pad_says(a, b, c, x, y);
        else if (!strcmp(what, "sleep")) becomes(ZMK_ACTIVITY_SLEEP);
        else if (!strcmp(what, "awake")) becomes(ZMK_ACTIVITY_ACTIVE);
        else if (!strcmp(what, "idle")) becomes(ZMK_ACTIVITY_IDLE);
        else if (!strcmp(what, "runs")) printf("%d\n", runs), runs = 0;
        else if (!strcmp(what, "unplug")) there = false;
        else if (!strcmp(what, "plug")) there = true;
        else if (!strcmp(what, "mute") && scanf("%d", &a)) mute = a;
        else if (!strcmp(what, "floats")) printf("%d\n", module_floats());
        else if (!strcmp(what, "power")) module_loses_power();
        else if (!strcmp(what, "get") && scanf("%i", &a)) printf("%d\n", module_register(a));
        else if (!strcmp(what, "full") && scanf("%d", &a)) full = a;
        else if (!strcmp(what, "busy") && scanf("%d", &a)) busy = a;
        else if (!strcmp(what, "click") && scanf("%d", &a)) put(&mouse_keys, (struct input_event){INPUT_EV_KEY, true, INPUT_BTN_0 + 1, a});
        else if (!strcmp(what, "press") && scanf("%d", &a)) module_presses(a, true);
        else if (!strcmp(what, "release") && scanf("%d", &a)) module_presses(a, false);
        else if (!strcmp(what, "turn") && scanf("%d", &a)) module_turns(a);
        else if (!strcmp(what, "told") && scanf("%d", &a)) show(a);
        else if (!strcmp(what, "screen")) module_says_screen();
        else if (!strcmp(what, "fed")) printf("%d\n", module_fed());
        else if (!module_does(what) && !acts(what)) stop(what);
        hand_out();
    }
    return 0;
}

// The half that talks to the computer: what both halves' modules have moved becomes what the computer gets, and keys change how.
#define DT_DRV_COMPAT tuple_behavior_tune

#include <drivers/behavior.h>
#include <zephyr/input/input.h>
#include <zephyr/kernel.h>
#include <zephyr/settings/settings.h>
#include <zmk/behavior.h>
#include <zmk/event_manager.h>
#include <zmk/events/keycode_state_changed.h>
#include <zmk/hid.h>
#include <zmk/keymap.h>
#include <zmk/keys.h>
#include "../core/hand.h"
#include "../core/use.h"
#include "module.h"

bool tell_used(uint8_t half, pointer_t all) {
    static pointer_t last[2], result;
    static uint8_t buttons[2];
    keys_t keys = {.layers = zmk_keymap_layer_state(), .held = zmk_hid_get_mouse_report()->body.buttons};
    pointer_t out = use(half, use_since(last[half], all), keys);
    last[half] = all;
    buttons[half] = out.buttons;
    result.x += out.x;
    result.y += out.y;
    result.h += out.h;
    result.v += out.v;
    result.buttons = buttons[LHS] | buttons[RHS];
    return tell(result) && !use_is_waiting();
}

// ---- a module on the other half

#define THEIRS (DT_PROP(MODULE, on_rhs) ? LHS : RHS)
#define LET_GO_AFTER K_MSEC(1000)           // it says every 200 ms that one is still down. Else the link was lost, and with it the end

static pointer_t theirs;

static void use_theirs(struct k_work *work) {
    if (!tell_used(THEIRS, theirs)) k_work_reschedule(k_work_delayable_from_work(work), AGAIN);
}

static K_WORK_DELAYABLE_DEFINE(theirs_work, use_theirs);

static void let_go(struct k_work *work) {
    theirs.buttons = 0;
    k_work_reschedule(&theirs_work, K_NO_WAIT);
}

static K_WORK_DELAYABLE_DEFINE(let_go_work, let_go);

static void take_button(uint16_t code, bool down) {
    WRITE_BIT(theirs.buttons, code - INPUT_BTN_0, down);
    if (down) k_work_reschedule(&let_go_work, LET_GO_AFTER);
}

static void receive(struct input_event *event, void *unused) {
    if (event->type == INPUT_EV_KEY) take_button(event->code, event->value);
    else if (event->type != INPUT_EV_REL) return;
    else if (event->code == SENSOR_EVENT) theirs.sensor = event->value;
    else if (event->code == INPUT_REL_X) theirs.x += event->value;
    else if (event->code == INPUT_REL_Y) theirs.y += event->value;
    else if (event->code == INPUT_REL_HWHEEL) theirs.h += event->value;
    else if (event->code == INPUT_REL_WHEEL) theirs.v += event->value;
    if (event->sync) k_work_reschedule(&theirs_work, K_NO_WAIT);
}

INPUT_CALLBACK_DEFINE(DEVICE_DT_GET(DT_INST(0, zmk_input_split)), receive, NULL);

// ---- typing

// Modifiers go together with pointing, and so do the keys for volume and the like, which are on a page of their own. Layers and mouse
// buttons don't come here.
static int key_changed(const zmk_event_t *event) {
    const struct zmk_keycode_state_changed *key = as_zmk_keycode_state_changed(event);
    if (key->state && key->usage_page == HID_USAGE_KEY && !is_mod(key->usage_page, key->keycode)) hand_types();
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(tuple_typing, key_changed);
ZMK_SUBSCRIPTION(tuple_typing, zmk_keycode_state_changed);

// ---- the settings, and the keys for them

static int restore(const char *name, size_t length, settings_read_cb read, void *from) {
    uint16_t packed[TUNING_SIZE];
    if (!settings_name_steq(name, "tuning", NULL)) return -ENOENT;
    if (length != sizeof(packed)) return -EINVAL;
    int count = read(from, packed, sizeof(packed));
    if (count == sizeof(packed)) tuning_unpack(packed);
    return MIN(count, 0);
}

SETTINGS_STATIC_HANDLER_DEFINE(tuple, "tuple", NULL, restore, NULL, NULL);

#define STORE_AFTER K_SECONDS(5)            // ZMK's own minute is too long for somebody who sets the speed and switches off

static void store(struct k_work *work) {
    uint16_t packed[TUNING_SIZE];
    tuning_pack(packed);
    settings_save_one("tuple/tuning", packed, sizeof(packed));
}

static K_WORK_DELAYABLE_DEFINE(store_work, store);

static int pressed(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event) {
    use_tune(binding->param1);
    k_work_reschedule(&store_work, STORE_AFTER);
    return ZMK_BEHAVIOR_OPAQUE;
}

static int released(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event) {
    return ZMK_BEHAVIOR_OPAQUE;
}

#if IS_ENABLED(CONFIG_ZMK_BEHAVIOR_METADATA)

#define NAMED(what, name) {.display_name = name, .type = BEHAVIOR_PARAMETER_VALUE_TYPE_VALUE, .value = what}

// What ZMK Studio lists
static const struct behavior_parameter_value_metadata names[] = {
    NAMED(SLOWER, "Slower"), NAMED(FASTER, "Faster"), NAMED(SCROLL_SLOWER, "Scroll slower"), NAMED(SCROLL_FASTER, "Scroll faster"),
    NAMED(TURN_LEFT, "Turn left"), NAMED(TURN_RIGHT, "Turn right"), NAMED(FLIP_SCROLL, "Scroll the other way"), NAMED(RESET_TUNING, "As new"),
    NAMED(IGNORE_TYPING, "Pause while typing"),
};
static const struct behavior_parameter_metadata_set set = {.param1_values = names, .param1_values_len = ARRAY_SIZE(names)};
static const struct behavior_parameter_metadata metadata = {.sets_len = 1, .sets = &set};

#endif

static const struct behavior_driver_api api = {
    .binding_pressed = pressed,
    .binding_released = released,
#if IS_ENABLED(CONFIG_ZMK_BEHAVIOR_METADATA)
    .parameter_metadata = &metadata,
#endif
};

BEHAVIOR_DT_INST_DEFINE(0, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &api);

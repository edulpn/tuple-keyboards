// What the screens of both halves show. Only the half that talks to the computer knows it, and tells the other one with a behaviour.
#define DT_DRV_COMPAT tuple_behavior_show

#include <drivers/behavior.h>
#include <zephyr/device.h>
#include <zephyr/kernel.h>
#include <zmk/behavior.h>
#include "../core/screen.h"
#include "module.h"

#define CAPS_AT 8

static void show(uint32_t what) {
    screen_show(what & BIT_MASK(CAPS_AT), what >> CAPS_AT);
    module_look();
}

#if IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)

#include <zmk/activity.h>
#include <zmk/event_manager.h>
#include <zmk/events/activity_state_changed.h>
#include <zmk/events/hid_indicators_changed.h>
#include <zmk/events/layer_state_changed.h>
#include <zmk/hid_indicators.h>
#include <zmk/keymap.h>
#include <zmk/split/central.h>

#define CAPS_LOCK BIT(1)                    // among the computer's lights for a keyboard
#define REPEAT K_SECONDS(5)                 // while somebody types: what is sent while the other half is off or out of reach is lost

static void send(struct k_work *work) {
    bool caps = zmk_hid_indicators_get_current_profile() & CAPS_LOCK;
    uint32_t now = zmk_keymap_highest_layer_active() | caps << CAPS_AT;
    show(now);
    struct zmk_behavior_binding binding = {.behavior_dev = DEVICE_DT_NAME(DT_DRV_INST(0)), .param1 = now};
    zmk_split_central_invoke_behavior(0, &binding, (struct zmk_behavior_binding_event){0}, true);
    if (zmk_activity_get_state() == ZMK_ACTIVITY_ACTIVE) k_work_reschedule(k_work_delayable_from_work(work), REPEAT);
}

static K_WORK_DELAYABLE_DEFINE(sending, send);

static int changed(const zmk_event_t *event) {
    k_work_reschedule(&sending, K_NO_WAIT);
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(tuple_show, changed);
ZMK_SUBSCRIPTION(tuple_show, zmk_layer_state_changed);
ZMK_SUBSCRIPTION(tuple_show, zmk_hid_indicators_changed);
ZMK_SUBSCRIPTION(tuple_show, zmk_activity_state_changed);

#endif

static int told(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event) {
    show(binding->param1);
    return ZMK_BEHAVIOR_OPAQUE;
}

static int released(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event) {
    return ZMK_BEHAVIOR_OPAQUE;
}

static const struct behavior_driver_api api = {.binding_pressed = told, .binding_released = released};

BEHAVIOR_DT_INST_DEFINE(0, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &api);

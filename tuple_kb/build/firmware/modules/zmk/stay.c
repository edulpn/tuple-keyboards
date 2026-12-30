// A switch on a module keeps its layer on for as long as it is on. To ZMK it is a key that is held, and any other key for the same layer
// takes that layer away when it is let go of. Then this one is pressed again.
#include "module.h"
#include <string.h>
#include <zephyr/kernel.h>
#include <zmk/behavior.h>
#include <zmk/event_manager.h>
#include <zmk/events/layer_state_changed.h>
#include <zmk/events/position_state_changed.h>
#include <zmk/keymap.h>

#define FIRST DT_PROP(MODULE, modules_from)
#define MOST 32                             // keys that all modules together have

static uint32_t held;                       // of the modules' keys, those that are a layer

static const struct zmk_behavior_binding *layer_key(uint8_t key) {
    const struct zmk_behavior_binding *does = zmk_keymap_get_layer_binding_at_idx(0, FIRST + key);
    return does && does->behavior_dev && !strcmp(does->behavior_dev, DEVICE_DT_NAME(DT_NODELABEL(mo))) ? does : NULL;
}

static void press_again(struct k_work *work) {
    for (uint8_t key = 0; key < MOST; key++) {
        const struct zmk_behavior_binding *does = held & BIT(key) ? layer_key(key) : NULL;
        if (!does || zmk_keymap_layer_state() & BIT(does->param1)) continue;
        struct zmk_behavior_binding_event event = {.position = FIRST + key, .timestamp = k_uptime_get()};
        zmk_behavior_invoke_binding(does, event, true);
    }
}

static K_WORK_DELAYABLE_DEFINE(again, press_again);

static int key_moved(const zmk_event_t *event) {
    const struct zmk_position_state_changed *key = as_zmk_position_state_changed(event);
    if (key->position < FIRST || key->position >= FIRST + MOST) return ZMK_EV_EVENT_BUBBLE;
    WRITE_BIT(held, key->position - FIRST, key->state && layer_key(key->position - FIRST));
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(tuple_stay, key_moved);
ZMK_SUBSCRIPTION(tuple_stay, zmk_position_state_changed);

// Not at once: it may be the switch itself that was just put off, and ZMK is still at it.
static int layer_changed(const zmk_event_t *event) {
    if (held) k_work_reschedule(&again, K_NO_WAIT);
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(tuple_stay_layers, layer_changed);
ZMK_SUBSCRIPTION(tuple_stay_layers, zmk_layer_state_changed);

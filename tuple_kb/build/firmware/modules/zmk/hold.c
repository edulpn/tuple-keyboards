// A key that is a layer while it is held and something else when it is tapped, for a keyboard with a pointer. One of ZMK's own such keys
// decides which it is. The pointer knows of it from the start: see core/use.h.
#define DT_DRV_COMPAT tuple_behavior_layer_tap

#include <string.h>
#include <drivers/behavior.h>
#include <zmk/behavior.h>
#include <zmk/event_manager.h>
#include <zmk/events/position_state_changed.h>
#include <zmk/keymap.h>
#include "../core/use.h"

#define SURELY_HELD 10000                   // ms

typedef struct {
    const char *decides;
} hold_t;

static const char *who_decides(const char *name) {
    const hold_t *settings = zmk_behavior_get_binding(name)->config;
    return settings->decides;
}

static int pass_on(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event, bool down) {
    struct zmk_behavior_binding to = {
        .behavior_dev = who_decides(binding->behavior_dev), .param1 = binding->param1, .param2 = binding->param2};
    return zmk_behavior_invoke_binding(&to, event, down);
}

static int pressed(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event) {
    use_hold(binding->param1, true);
    return pass_on(binding, event, true);
}

// ZMK goes by the time at which a key is let go of
static int released(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event) {
    use_hold(binding->param1, false);
    if (use_has_scrolled()) event.timestamp += SURELY_HELD;
    return pass_on(binding, event, false);
}

static bool does(uint8_t layer, uint32_t key, const char *what) {
    const struct zmk_behavior_binding *binding = zmk_keymap_get_layer_binding_at_idx(layer, key);
    return binding && binding->behavior_dev && !strcmp(binding->behavior_dev, what);
}

// What the key does once these layers are on
static bool is_button(uint32_t layers, uint32_t key) {
    uint8_t layer = ZMK_KEYMAP_LAYERS_LEN - 1;
    while (layer && (!(layers & BIT(layer)) || does(layer, key, DEVICE_DT_NAME(DT_NODELABEL(trans))))) layer--;
    return does(layer, key, DEVICE_DT_NAME(DT_NODELABEL(mkp)));
}

// Our files are linked before ZMK's own, so this hears of a key before ZMK keeps it back. The workflow checks that where it builds them.
static int key_moved(const zmk_event_t *event) {
    const struct zmk_position_state_changed *key = as_zmk_position_state_changed(event);
    uint32_t on = zmk_keymap_layer_state(), layers = on | use_held();
    if (key->state && layers != on && is_button(layers, key->position)) use_press_button();
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(tuple_hold, key_moved);
ZMK_SUBSCRIPTION(tuple_hold, zmk_position_state_changed);

#if IS_ENABLED(CONFIG_ZMK_BEHAVIOR_METADATA)

static int metadata(const struct device *device, struct behavior_parameter_metadata *out) {
    const hold_t *settings = device->config;
    return behavior_get_parameter_metadata(zmk_behavior_get_binding(settings->decides), out);
}

#endif

static const struct behavior_driver_api api = {
    .binding_pressed = pressed,
    .binding_released = released,
#if IS_ENABLED(CONFIG_ZMK_BEHAVIOR_METADATA)
    .get_parameter_metadata = metadata,
#endif
};

#define DEFINE(n) \
    static const hold_t settings_##n = {.decides = DEVICE_DT_NAME(DT_INST_PHANDLE(n, decides))}; \
    BEHAVIOR_DT_INST_DEFINE(n, NULL, NULL, NULL, &settings_##n, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &api);

DT_INST_FOREACH_STATUS_OKAY(DEFINE)

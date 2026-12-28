// One step of the scroll wheel, for a click of a knob. ZMK's own scrolling moves for as long as its key is down. A knob that turns fast
// fills the queue of those keys, a release gets lost, and it would scroll for ever. Here a release does nothing.
#define DT_DRV_COMPAT tuple_behavior_wheel

#include <drivers/behavior.h>
#include <zephyr/device.h>
#include <zephyr/input/input.h>
#include <zmk/behavior.h>

static int pressed(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event) {
    static int steps;                       // that are still to be told: Zephyr's queue can be full too
    steps += binding->param1 ? 1 : -1;
    // ZMK listens to this device of its own for scrolling
    if (!input_report_rel(DEVICE_DT_GET(DT_NODELABEL(msc)), INPUT_REL_WHEEL, steps, true, K_NO_WAIT)) steps = 0;
    return ZMK_BEHAVIOR_OPAQUE;
}

static int released(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event) {
    return ZMK_BEHAVIOR_OPAQUE;
}

static const struct behavior_driver_api api = {.binding_pressed = pressed, .binding_released = released};

BEHAVIOR_DT_INST_DEFINE(0, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &api);

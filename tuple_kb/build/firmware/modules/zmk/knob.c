// What can be turned on a half's module, as ZMK's knobs: core/bay.h numbers them. They are there whether the module has any or not. Each
// click is one degree of a turn that has 360.
#define DT_DRV_COMPAT tuple_knob

#include <zephyr/drivers/sensor.h>
#include "module.h"

typedef struct {
    const struct device *device;
    sensor_trigger_handler_t turned;
    const struct sensor_trigger *trigger;
    int8_t clicks;                          // that ZMK hasn't asked for yet
} turn_t;

static turn_t turns[TURNS];

static turn_t *of(const struct device *device) {
    return &turns[*(const uint8_t *)device->config];
}

static int on_turn(const struct device *device, const struct sensor_trigger *trigger, sensor_trigger_handler_t handler) {
    turn_t *turn = of(device);
    turn->device = device;
    turn->trigger = trigger;
    turn->turned = handler;
    return 0;
}

static int fetch(const struct device *device, enum sensor_channel channel) {
    return 0;
}

static int get(const struct device *device, enum sensor_channel channel, struct sensor_value *value) {
    if (channel != SENSOR_CHAN_ROTATION) return -ENOTSUP;
    turn_t *turn = of(device);
    *value = (struct sensor_value){.val1 = turn->clicks};
    turn->clicks = 0;
    return 0;
}

static const struct sensor_driver_api api = {.trigger_set = on_turn, .sample_fetch = fetch, .channel_get = get};

#define KNOB(n) \
    static const uint8_t which_##n = DT_INST_PROP(n, which); \
    DEVICE_DT_INST_DEFINE(n, NULL, NULL, NULL, &which_##n, POST_KERNEL, CONFIG_SENSOR_INIT_PRIORITY, &api);
DT_INST_FOREACH_STATUS_OKAY(KNOB)

void tell_turn(uint8_t which, int8_t by) {
    turn_t *turn = &turns[which];
    turn->clicks += by;
    if (by && turn->turned) turn->turned(turn->device, turn->trigger);
}

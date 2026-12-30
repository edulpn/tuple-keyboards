// The knob of a half's module as ZMK knows one, whether the module has any or not. Each click is one degree of a turn that has 360.
#define DT_DRV_COMPAT tuple_knob

#include <zephyr/drivers/sensor.h>
#include "module.h"

static sensor_trigger_handler_t turned;
static const struct sensor_trigger *trigger;
static int8_t clicks;                       // that ZMK hasn't asked for yet

static int on_turn(const struct device *device, const struct sensor_trigger *of, sensor_trigger_handler_t handler) {
    trigger = of;
    turned = handler;
    return 0;
}

static int fetch(const struct device *device, enum sensor_channel channel) {
    return 0;
}

static int get(const struct device *device, enum sensor_channel channel, struct sensor_value *value) {
    if (channel != SENSOR_CHAN_ROTATION) return -ENOTSUP;
    *value = (struct sensor_value){.val1 = clicks};
    clicks = 0;
    return 0;
}

static const struct sensor_driver_api api = {.trigger_set = on_turn, .sample_fetch = fetch, .channel_get = get};

DEVICE_DT_INST_DEFINE(0, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_SENSOR_INIT_PRIORITY, &api);

void tell_knob(int8_t by) {
    clicks += by;
    if (by && turned) turned(DEVICE_DT_INST_GET(0), trigger);
}

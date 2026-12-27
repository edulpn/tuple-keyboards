// Three knobs as ZMK knows them, whether the cartridge has any or not. Each detent is one degree of a turn that has 360 of them.
#define DT_DRV_COMPAT tuple_cartridge_knob

#include <zephyr/drivers/sensor.h>
#include "zmk.h"

typedef struct {
    sensor_trigger_handler_t turned;
    const struct sensor_trigger *trigger;
    int8_t detents;                         // that ZMK hasn't asked for yet
} knob_data_t;

static int on_turn(const struct device *device, const struct sensor_trigger *trigger, sensor_trigger_handler_t handler) {
    knob_data_t *data = device->data;
    data->trigger = trigger;
    data->turned = handler;
    return 0;
}

static int fetch(const struct device *device, enum sensor_channel channel) {
    return 0;
}

static int get(const struct device *device, enum sensor_channel channel, struct sensor_value *value) {
    if (channel != SENSOR_CHAN_ROTATION) return -ENOTSUP;
    knob_data_t *data = device->data;
    *value = (struct sensor_value){.val1 = data->detents};
    data->detents = 0;
    return 0;
}

static const struct sensor_driver_api api = {.trigger_set = on_turn, .sample_fetch = fetch, .channel_get = get};

#define KNOB(n)                                                                                                                              \
    static knob_data_t data_##n;                                                                                                             \
    DEVICE_DT_INST_DEFINE(n, NULL, NULL, &data_##n, NULL, POST_KERNEL, CONFIG_SENSOR_INIT_PRIORITY, &api);

DT_INST_FOREACH_STATUS_OKAY(KNOB)

#define KNOB_DEVICE(n) [DT_INST_REG_ADDR(n) % MAX_KNOBS] = DEVICE_DT_INST_GET(n),

static const struct device *const knobs[MAX_KNOBS] = {DT_INST_FOREACH_STATUS_OKAY(KNOB_DEVICE)};

void knob_report(uint8_t knob, int8_t detents) {
    knob_data_t *data = knobs[knob]->data;
    data->detents += detents;
    if (data->turned) data->turned(knobs[knob], data->trigger);
}

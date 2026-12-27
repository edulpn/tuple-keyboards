// What a cartridge's description says about its movements, on the half that talks to the computer: they scroll while a layer is on, and they
// switch the mouse layer on.
#define DT_DRV_COMPAT tuple_input_processor_cartridge

#include <drivers/input_processor.h>
#include <zmk/keymap.h>
#include "../core/pointer.h"
#include "zmk.h"

#define MOUSE_LAYER_PROCESSOR DEVICE_DT_GET(DT_INST_PHANDLE(0, mouse_layer))

static bool scrolls(const description_t *description) {
    for (uint8_t layer = 0; layer < LAYERS; layer++)
        if (description->scroll_layers & BIT(layer) && zmk_keymap_layer_active(layer)) return true;
    return false;
}

static void turn_into_scrolling(struct input_event *event, uint8_t half, uint16_t step) {
    static int32_t rest[2][2];
    bool along = event->code == INPUT_REL_Y;
    event->code = along ? INPUT_REL_WHEEL : INPUT_REL_HWHEEL;
    event->value = pointer_steps(&rest[half][along], along ? -event->value : event->value, MAX(step, 1));
}

static int handle(const struct device *device, struct input_event *event, uint32_t half, uint32_t unused,
                  struct zmk_input_processor_state *state) {
    const description_t *description = half_description(half);
    if (!description || event->type != INPUT_EV_REL) return ZMK_INPUT_PROC_CONTINUE;
    bool moves = event->code == INPUT_REL_X || event->code == INPUT_REL_Y;
    if (moves && scrolls(description)) {
        turn_into_scrolling(event, half, description->scroll_step);
    } else if (description->mouse_ms) {
        return zmk_input_processor_handle_event(MOUSE_LAYER_PROCESSOR, event, LAYER_MOUSE, description->mouse_ms, state);
    }
    return ZMK_INPUT_PROC_CONTINUE;
}

static const struct zmk_input_processor_driver_api api = {.handle_event = handle};

DEVICE_DT_INST_DEFINE(0, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &api);

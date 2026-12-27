// What a cartridge's description says about its movements, on the half that talks to the computer: they scroll while a layer is on, and they
// switch the mouse layer on. While somebody types, a cartridge can have itself left alone.
#define DT_DRV_COMPAT tuple_input_processor_cartridge

#include <drivers/input_processor.h>
#include <zmk/event_manager.h>
#include <zmk/events/keycode_state_changed.h>
#include <zmk/keymap.h>
#include <zmk/keys.h>
#include "../core/hand.h"
#include "../core/pointer.h"
#include "zmk.h"

#define MOUSE_LAYER_PROCESSOR DEVICE_DT_GET(DT_INST_PHANDLE(0, mouse_layer))

static bool scrolls(const description_t *description) {
    for (uint8_t layer = 0; layer < LAYERS; layer++)
        if (description->scroll_layers & BIT(layer) && zmk_keymap_layer_active(layer)) return true;
    return false;
}

static void turn_into_scrolling(struct input_event *event, uint8_t half, int16_t step) {
    static int32_t rest[2][2];
    bool along = event->code == INPUT_REL_Y;
    event->code = along ? INPUT_REL_WHEEL : INPUT_REL_HWHEEL;
    event->value = pointer_steps(&rest[half][along], along ? -event->value : event->value, step);
}

// Modifiers go together with pointing, and layers and mouse buttons don't come here. Everything else is typing.
static int key_changed(const zmk_event_t *event) {
    const struct zmk_keycode_state_changed *key = as_zmk_keycode_state_changed(event);
    if (key->state && !is_mod(key->usage_page, key->keycode)) hand_types();
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(tuple_typing, key_changed);
ZMK_SUBSCRIPTION(tuple_typing, zmk_keycode_state_changed);

// A button that is let go of always gets through: it may have gone down before.
static bool is_brush(const struct input_event *event, uint16_t typing_ms) {
    return hand_is_typing(typing_ms) && (event->type == INPUT_EV_REL || event->value);
}

static int handle(const struct device *device, struct input_event *event, uint32_t half, uint32_t unused,
                  struct zmk_input_processor_state *state) {
    const description_t *description = half_description(half);
    if (!description) return ZMK_INPUT_PROC_CONTINUE;
    if (is_brush(event, description->typing_ms)) return ZMK_INPUT_PROC_STOP;
    if (event->type != INPUT_EV_REL) return ZMK_INPUT_PROC_CONTINUE;
    bool moves = event->code == INPUT_REL_X || event->code == INPUT_REL_Y;
    if (moves && scrolls(description)) {
        turn_into_scrolling(event, half, description->scroll_step);
    } else if (moves && description->mouse_ms && hand_points(half, event->value, 0)) {
        return zmk_input_processor_handle_event(MOUSE_LAYER_PROCESSOR, event, LAYER_MOUSE, description->mouse_ms, state);
    }
    return ZMK_INPUT_PROC_CONTINUE;
}

static const struct zmk_input_processor_driver_api api = {.handle_event = handle};

DEVICE_DT_INST_DEFINE(0, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &api);

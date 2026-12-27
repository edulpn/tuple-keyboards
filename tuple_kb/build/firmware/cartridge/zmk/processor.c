// What a cartridge's description says about its movements, on the half that talks to the computer: they scroll while a layer is on. While
// somebody types, a cartridge can have itself left alone.
#define DT_DRV_COMPAT tuple_input_processor_cartridge

#include <drivers/input_processor.h>
#include <zmk/event_manager.h>
#include <zmk/events/keycode_state_changed.h>
#include <zmk/hid.h>
#include <zmk/keymap.h>
#include <zmk/keys.h>
#include "../core/hand.h"
#include "../core/pointer.h"
#include "zmk.h"

// Moving with a button held drags something, also while the layer is on that has the button.
static bool scrolls(const description_t *description) {
    if (zmk_hid_get_mouse_report()->body.buttons) return false;
    for (uint8_t layer = 0; layer < LAYERS; layer++)
        if (description->scroll_layers & BIT(layer) && zmk_keymap_layer_active(layer)) return true;
    return false;
}

static void turn_into_scrolling(struct input_event *event, uint8_t half, int16_t step) {
    static scroll_t scroll[2];
    bool along = event->code == INPUT_REL_Y;
    event->code = along ? INPUT_REL_WHEEL : INPUT_REL_HWHEEL;
    event->value = pointer_scroll(&scroll[half], along, along ? -event->value : event->value, step);
}

// Modifiers go together with pointing, and so do the keys for volume and the like, which are on a page of their own. Layers and mouse
// buttons don't come here.
static int key_changed(const zmk_event_t *event) {
    const struct zmk_keycode_state_changed *key = as_zmk_keycode_state_changed(event);
    if (key->state && key->usage_page == HID_USAGE_KEY && !is_mod(key->usage_page, key->keycode)) hand_types();
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(tuple_typing, key_changed);
ZMK_SUBSCRIPTION(tuple_typing, zmk_keycode_state_changed);

// What a hand that types brushes against. A button that went down meanwhile stays out until it is let go of: ZMK counts who holds it.
static bool is_brush(const struct input_event *event, uint8_t half, bool typing) {
    static uint32_t brushed[2];
    if (event->type != INPUT_EV_KEY) return typing;
    uint32_t button = BIT(event->code - INPUT_BTN_0);
    if (event->value) WRITE_BIT(brushed[half], event->code - INPUT_BTN_0, typing);
    bool is_out = brushed[half] & button;
    if (!event->value) brushed[half] &= ~button;
    return is_out;
}

static int handle(const struct device *device, struct input_event *event, uint32_t half, uint32_t unused,
                  struct zmk_input_processor_state *state) {
    const description_t *description = half_description(half);
    if (is_brush(event, half, description && hand_is_typing(description->typing_ms))) return ZMK_INPUT_PROC_STOP;
    if (!description || event->type != INPUT_EV_REL) return ZMK_INPUT_PROC_CONTINUE;
    bool moves = event->code == INPUT_REL_X || event->code == INPUT_REL_Y;
    if (moves && scrolls(description)) turn_into_scrolling(event, half, description->scroll_step);
    return ZMK_INPUT_PROC_CONTINUE;
}

static const struct zmk_input_processor_driver_api api = {.handle_event = handle};

DEVICE_DT_INST_DEFINE(0, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &api);

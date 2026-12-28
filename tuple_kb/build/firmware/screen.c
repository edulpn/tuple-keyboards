// What a module's screen shows: the layer, and whether caps lock is on. Both halves know both, so it can be on either.
#include "quantum.h"

static const char *const layers[] = SCREEN_LAYERS;

// on the right half a module goes in turned by half a turn
oled_rotation_t oled_init_kb(oled_rotation_t rotation) {
    return oled_init_user(is_keyboard_left() ? OLED_ROTATION_0 : OLED_ROTATION_180);
}

bool oled_task_kb(void) {
    if (!oled_task_user()) {
        return false;
    }
    uint8_t layer = get_highest_layer(layer_state | default_layer_state);
    oled_write_ln(SCREEN_TITLE, false);
    oled_advance_page(true);
    oled_write_ln(layer < ARRAY_SIZE(layers) ? layers[layer] : "", false);
    oled_write_ln(host_keyboard_led_state().caps_lock ? "CAPS LOCK" : "", false);
    return false;
}

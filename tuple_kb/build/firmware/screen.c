// What a module's screen shows: the layer, and whether caps lock is on. Both halves know both, so it can be on either.
#include "quantum.h"

static const char *const layers[] = SCREEN_LAYERS;

// on the right half a module goes in turned by half a turn
oled_rotation_t oled_init_kb(oled_rotation_t rotation) {
    return is_keyboard_left() ? OLED_ROTATION_0 : OLED_ROTATION_180;
}

#define JUST_NOW_MS 1000

// Both halves know when a key was last pressed on either, so the screen stays on for as long after that. QMK's own way, SPLIT_OLED_ENABLE,
// would keep it off beside a half without a screen.
bool oled_task_kb(void) {
    if (last_input_activity_elapsed() < JUST_NOW_MS) oled_on();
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

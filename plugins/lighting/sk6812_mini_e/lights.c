#include "split_util.h"
#include "transactions.h"

#define ASK_MS 500

bool bay_has_screen(void);                  // modules/core/bay.h

// Both halves' displays and LEDs run from one supply, so with a display in either half every key gets less light. The half with the computer
// asks the other one, and tells it about its own. Until they have spoken, each takes it that there is one.
static bool other_has_screen = true;

static void on_asked(uint8_t in_size, const void *in, uint8_t out_size, void *out) {
    other_has_screen = *(const uint8_t *)in;
    *(uint8_t *)out = bay_has_screen();
}

void housekeeping_task_kb(void) {
    static uint32_t asked;
    if (!is_keyboard_master() || timer_elapsed32(asked) < ASK_MS) return;
    asked = timer_read32();
    uint8_t mine = bay_has_screen(), theirs = true;
    bool answered = is_transport_connected() && transaction_rpc_exec(TUPLE_SCREENS, sizeof(mine), &mine, sizeof(theirs), &theirs);
    other_has_screen = !answered || theirs;
}

rgb_t rgb_matrix_hsv_to_rgb(hsv_t hsv) {
    if (other_has_screen || bay_has_screen()) hsv.v = (uint16_t)hsv.v * BESIDE_SCREEN / RGB_MATRIX_MAXIMUM_BRIGHTNESS;
    return hsv_to_rgb(hsv);
}

// QMK keeps to the cap when a key changes the brightness, but not when it reads back what an earlier firmware stored.
void keyboard_post_init_kb(void) {
    if (rgb_matrix_config.hsv.v > RGB_MATRIX_MAXIMUM_BRIGHTNESS) {
        rgb_matrix_config.hsv.v = RGB_MATRIX_MAXIMUM_BRIGHTNESS;
    }
    transaction_register_rpc(TUPLE_SCREENS, on_asked);
    keyboard_post_init_user();
}

#include "modules/core/bay.h"
#include "split_util.h"
#include "transactions.h"

#define ASK_MS 500
enum { FULL = 0x5A, DIMMED = 0xA5 };        // what the halves tell each other. Anything else, such as an empty buffer, is no answer

// Both halves run from one supply, so a module that draws a lot, in either of them, leaves less for every LED. The half with the computer
// asks the other one, and tells it about its own module. Until they have spoken, each takes it that the other one has such a module.
static bool other_dims = true;

static uint8_t to_tell(void) {
    return bay_dims_leds() ? DIMMED : FULL;
}

static void on_asked(uint8_t in_size, const void *in, uint8_t out_size, void *out) {
    other_dims = *(const uint8_t *)in != FULL;
    *(uint8_t *)out = to_tell();
}

// One question that gets lost changes nothing. After a few of them QMK says itself that the other half is gone.
void housekeeping_task_kb(void) {
    static uint32_t asked;
    if (!is_keyboard_master() || timer_elapsed32(asked) < ASK_MS) return;
    asked = timer_read32();
    uint8_t ours = to_tell(), theirs = DIMMED;
    if (!is_transport_connected()) other_dims = true;
    else if (transaction_rpc_exec(TUPLE_DIMS, sizeof(ours), &ours, sizeof(theirs), &theirs)) other_dims = theirs != FULL;
}

rgb_t rgb_matrix_hsv_to_rgb(hsv_t hsv) {
    if (other_dims || bay_dims_leds()) hsv.v = (uint16_t)hsv.v * DIMMED_BRIGHTNESS / RGB_MATRIX_MAXIMUM_BRIGHTNESS;
    return hsv_to_rgb(hsv);
}

// QMK keeps to the cap when a key changes the brightness, but not when it reads back what an earlier firmware stored.
void keyboard_post_init_kb(void) {
    if (rgb_matrix_config.hsv.v > RGB_MATRIX_MAXIMUM_BRIGHTNESS) {
        rgb_matrix_config.hsv.v = RGB_MATRIX_MAXIMUM_BRIGHTNESS;
    }
    transaction_register_rpc(TUPLE_DIMS, on_asked);
    keyboard_post_init_user();
}

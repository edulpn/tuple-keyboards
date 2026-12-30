// The LEDs' code of one half, with a stand-in for QMK and for the other half. Reads commands, and prints how bright an LED is made.
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "quantum.h"

typedef struct {
    uint8_t h, s, v;
} hsv_t;
typedef struct {
    uint8_t r, g, b;
} rgb_t;
static struct {
    hsv_t hsv;
} rgb_matrix_config = {{0, 0, RGB_MATRIX_MAXIMUM_BRIGHTNESS}};
static rgb_t hsv_to_rgb(hsv_t hsv) {
    return (rgb_t){hsv.v, hsv.v, hsv.v};
}
void keyboard_post_init_user(void) {}

#include "sk6812_mini_e/lights.c"

static uint32_t now;
static bool master, linked = true, deaf, screen, others_screen;
static slave_callback_t on_call;

uint32_t timer_read32(void) { return now; }
bool is_keyboard_master(void) { return master; }
bool is_transport_connected(void) { return linked; }
bool bay_has_screen(void) { return screen; }
void transaction_register_rpc(int8_t id, slave_callback_t callback) {
    assert(id == TUPLE_SCREENS);
    on_call = callback;
}
bool transaction_rpc_exec(int8_t id, uint8_t in_size, const void *in, uint8_t out_size, void *out) {
    assert(master && id == TUPLE_SCREENS && in_size == 1 && out_size == 1 && *(const uint8_t *)in == screen);
    if (deaf) return false;
    *(uint8_t *)out = others_screen;
    return true;
}

int main(void) {
    char what[16];
    int a = 0;
    bool started = false;
    while (scanf("%15s", what) == 1) {
        if (strcmp(what, "lit")) assert(scanf("%d", &a) == 1);
        if (!strcmp(what, "stored")) rgb_matrix_config.hsv.v = a;
        if (!started && strcmp(what, "stored")) keyboard_post_init_kb();
        started |= strcmp(what, "stored") != 0;
        if (!strcmp(what, "master")) master = a;
        if (!strcmp(what, "linked")) linked = a;
        if (!strcmp(what, "deaf")) deaf = a;
        if (!strcmp(what, "screen")) screen = a;
        if (!strcmp(what, "other")) others_screen = a;
        if (!strcmp(what, "lit")) printf("%d ", rgb_matrix_hsv_to_rgb(rgb_matrix_config.hsv).r);
        if (strcmp(what, "run")) continue;
        for (int ms = 0; ms < a; ms++, now++) {
            housekeeping_task_kb();
            uint8_t theirs = others_screen, ours = 2;
            if (!master && linked && !deaf && now % 500 == 0) {
                on_call(1, &theirs, 1, &ours);
                assert(ours == screen);
            }
        }
    }
}

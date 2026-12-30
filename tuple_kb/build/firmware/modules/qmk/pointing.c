// The pointing modules of both halves. The link between the halves only carries the latest report, so movement in between would be lost. So
// each half reports how far its pointer has gone in all, and the half that talks to the computer takes the differences.
#include "pointing_device.h"
#include "../core/bay.h"
#include "../core/hand.h"
#include "../core/use.h"
#include "quantum.h"
#include "split_util.h"

// The other half also has to say what moves its pointer. It has four buttons at most, so that fits beside them.
#define SENSOR_AT 4
#define BUTTONS ((1 << SENSOR_AT) - 1)
_Static_assert(SENSORS <= 1 << (8 - SENSOR_AT), "every sensor has a number there");

static bool ignored[2];                     // what moves a half's pointer before the next report

bool pointing_device_driver_init(void) {
    return true;                            // half.c starts it
}

void pointing_device_init_kb(void) {
    uint16_t stored[TUNING_SIZE];
    eeconfig_read_kb_datablock(stored, 0, sizeof(stored));
    tuning_unpack(stored);
}

static void store_tuning(void) {
    uint16_t stored[TUNING_SIZE];
    tuning_pack(stored);
    eeconfig_update_kb_datablock(stored, 0, sizeof(stored));
}

static void ignore_modules(void) {
    ignored[LHS] = ignored[RHS] = true;
    for (uint8_t which = 0; which < TURNS; which++) bay_turned(which);
}

// While the computer sleeps the half with USB asks for no reports, but both sensors go on. Whatever moved them meanwhile was nobody's hand.
// It comes in one go: the other half's before QMK says that the computer woke, and one's own after that. The knob's clicks aren't kept either.
void suspend_power_down_kb(void) {
    ignore_modules();
    suspend_power_down_user();
}

void suspend_wakeup_init_kb(void) {
    ignore_modules();
    suspend_wakeup_init_user();
}

report_mouse_t pointing_device_driver_get_report(report_mouse_t report) {
    report.x = pointer.x;
    report.y = pointer.y;
    report.h = pointer.h;
    report.v = pointer.v;
    report.buttons = pointer.buttons | pointer.sensor << SENSOR_AT;
    return report;
}

// The speed is ours: core/tuning.h
uint16_t pointing_device_driver_get_cpi(void) {
    return 0;
}

void pointing_device_driver_set_cpi(uint16_t cpi) {}

// What the key does once these layers are on
static bool is_button(layer_state_t layers, keypos_t key) {
    uint8_t layer = get_highest_layer(layers);
    while (layer && (!(layers >> layer & 1) || keymap_key_to_keycode(layer, key) == KC_TRANSPARENT)) layer--;
    return IS_MOUSEKEY_BUTTON(keymap_key_to_keycode(layer, key));
}

// Every key comes here as soon as it goes down or up, before QMK knows whether it is a tap.
bool pre_process_record_kb(uint16_t keycode, keyrecord_t *record) {
    layer_state_t layers = layer_state | use_held();
    if (IS_KEYEVENT(record->event) && record->event.pressed && layers != layer_state && is_button(layers, record->event.key)) use_press_button();
    if (IS_KEYEVENT(record->event) && IS_QK_LAYER_TAP(keycode)) use_hold(QK_LAYER_TAP_GET_LAYER(keycode), record->event.pressed);
    return pre_process_record_user(keycode, record);
}

// Modifiers, layers and mouse buttons go together with pointing. Everything else is typing.
bool process_record_kb(uint16_t keycode, keyrecord_t *record) {
    bool tapped = IS_QK_LAYER_TAP(keycode) && record->tap.count;
    if (tapped && record->event.pressed && use_has_scrolled()) return false;
    uint16_t types = tapped ? QK_LAYER_TAP_GET_TAP_KEYCODE(keycode) : keycode;
    if (record->event.pressed && IS_KEYEVENT(record->event) && IS_BASIC_KEYCODE(types)) hand_types();
    if (!process_record_user(keycode, record)) return false;
    if (keycode < QK_KB_0 || keycode >= QK_KB_0 + TUNES) return true;
    if (record->event.pressed) {
        use_tune(keycode - QK_KB_0);
        store_tuning();
    }
    return false;
}

static bool is_zero(pointer_t all) {
    return !(all.x || all.y || all.h || all.v);
}

static bool is_lost(uint8_t half) {
    return (half == LHS) != is_keyboard_left() && !is_transport_connected();
}

// Since the last time. A half that has just started counts from 0 again.
static pointer_t difference(uint8_t half, report_mouse_t report) {
    static pointer_t last[2];
    pointer_t all = {report.x, report.y, report.h, report.v, report.buttons & BUTTONS, report.buttons >> SENSOR_AT}, before = last[half], since = use_since(before, all);
    last[half] = all;
    if (ignored[half] || is_zero(before) || is_zero(all) || MAX(abs(since.x), abs(since.y)) > FURTHEST) since.x = since.y = since.h = since.v = 0;
    ignored[half] = is_lost(half);          // what it does meanwhile comes in one go when the link is back
    return since;
}

static report_mouse_t used(uint8_t half, pointer_t since, uint8_t held) {
    pointer_t out = use(half, since, (keys_t){.layers = layer_state, .held = held});
    return (report_mouse_t){.x = out.x, .y = out.y, .h = out.h, .v = out.v, .buttons = out.buttons};
}

report_mouse_t pointing_device_task_combined_kb(report_mouse_t lhs, report_mouse_t rhs) {
    if (is_lost(LHS)) lhs.buttons = 0;      // what it held would stay held
    if (is_lost(RHS)) rhs.buttons = 0;
    uint8_t held = mousekey_get_report().buttons | ((lhs.buttons | rhs.buttons) & BUTTONS);
    lhs = used(LHS, difference(LHS, lhs), held);
    rhs = used(RHS, difference(RHS, rhs), held);
    return pointing_device_task_combined_user(lhs, rhs);
}

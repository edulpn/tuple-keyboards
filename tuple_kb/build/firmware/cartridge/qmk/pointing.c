// The cartridges' pointers. The link between the halves only carries the latest report, so movement in between would be lost. So each half
// reports how far its pointer has gone in all, and the half that talks to the computer takes the differences.
#include "pointing_device.h"
#include "../core/hand.h"
#include "../core/pointer.h"
#include "qmk.h"
#include "split_util.h"

#define ASLEEP_MS 500                       // without a report: the computer slept, and what moved meanwhile was nobody's hand
#define FURTHEST 2048                       // counts between two reports: more than any hand moves

bool pointing_device_driver_init(void) {
    return true;
}

report_mouse_t pointing_device_driver_get_report(report_mouse_t report) {
    report.x = pointer.x;
    report.y = pointer.y;
    report.h = pointer.h;
    report.v = pointer.v;
    report.buttons = pointer.buttons;
    return report;
}

// The speed is the description's.
uint16_t pointing_device_driver_get_cpi(void) {
    return 0;
}

void pointing_device_driver_set_cpi(uint16_t cpi) {}

static bool is_zero(report_mouse_t all) {
    return !(all.x || all.y || all.h || all.v);
}

// Since the last time. A half that has just started counts from 0 again.
static report_mouse_t difference(report_mouse_t all, bool rhs, bool slept) {
    static report_mouse_t last[2];
    report_mouse_t before = last[rhs], since = all;
    since.x = (int16_t)(all.x - before.x);
    since.y = (int16_t)(all.y - before.y);
    since.h = (int8_t)(all.h - before.h);
    since.v = (int8_t)(all.v - before.v);
    if (slept || is_zero(before) || is_zero(all) || MAX(abs(since.x), abs(since.y)) > FURTHEST) since.x = since.y = since.h = since.v = 0;
    last[rhs] = all;
    return since;
}

static uint8_t held;                        // the mouse buttons, whether keys or on a cartridge

// Moving with a button held drags something, also while the layer is on that has the button.
static bool scrolls(const description_t *description) {
    if (held) return false;
    for (uint8_t layer = 0; layer < LAYERS; layer++)
        if (description->scroll_layers >> layer & 1 && layer_state_is(layer)) return true;
    return false;
}

// Modifiers, layers and mouse buttons go together with pointing. Everything else is typing.
bool process_record_kb(uint16_t keycode, keyrecord_t *record) {
    if (record->event.pressed && IS_KEYEVENT(record->event) && IS_BASIC_KEYCODE(keycode)) hand_types();
    return process_record_user(keycode, record);
}

// What a hand that types brushes against. A button that went down meanwhile stays out until it is let go of.
static report_mouse_t without_brushes(report_mouse_t since, bool typing, bool rhs) {
    static uint8_t down[2], brushed[2];
    if (typing) {
        since.x = since.y = since.h = since.v = 0;
        brushed[rhs] |= since.buttons & ~down[rhs];
    }
    down[rhs] = since.buttons;
    brushed[rhs] &= since.buttons;
    since.buttons &= ~brushed[rhs];
    return since;
}

static report_mouse_t used(report_mouse_t since, bool rhs) {
    static scroll_t scroll[2];
    const description_t *description = half_description(rhs);
    since = without_brushes(since, description && hand_is_typing(description->typing_ms), rhs);
    if (!description) return since;
    if (scrolls(description)) {
        since.h += pointer_scroll(&scroll[rhs], false, since.x, description->scroll_step);
        since.v += pointer_scroll(&scroll[rhs], true, -since.y, description->scroll_step);
        since.x = since.y = 0;
    }
    return since;
}

// What the other half held when the link was lost would stay held.
static void let_go(report_mouse_t *of_the_other_half) {
    if (!is_transport_connected()) of_the_other_half->buttons = 0;
}

report_mouse_t pointing_device_task_combined_kb(report_mouse_t lhs, report_mouse_t rhs) {
    static uint32_t last;
    bool slept = timer_elapsed32(last) > ASLEEP_MS;
    last = timer_read32();
    let_go(is_keyboard_left() ? &rhs : &lhs);
    held = mousekey_get_report().buttons | lhs.buttons | rhs.buttons;
    lhs = used(difference(lhs, false, slept), false);
    rhs = used(difference(rhs, true, slept), true);
    return pointing_device_task_combined_user(lhs, rhs);
}

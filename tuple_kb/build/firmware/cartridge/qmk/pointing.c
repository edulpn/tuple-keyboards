// The cartridges' pointers. The link between the halves only carries the latest report, so movement in between would be lost. So each half
// reports how far its pointer has gone in all, and the half that talks to the computer takes the differences.
#include "pointing_device.h"
#include "../core/pointer.h"
#include "qmk.h"

#define FURTHEST 2048                       // counts between two reports: more than any hand moves

static bool wakes_mouse_layer;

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
static report_mouse_t difference(report_mouse_t all, bool rhs) {
    static report_mouse_t last[2];
    report_mouse_t before = last[rhs], since = all;
    since.x = (int16_t)(all.x - before.x);
    since.y = (int16_t)(all.y - before.y);
    since.h = (int8_t)(all.h - before.h);
    since.v = (int8_t)(all.v - before.v);
    if (is_zero(before) || is_zero(all) || MAX(abs(since.x), abs(since.y)) > FURTHEST) since.x = since.y = since.h = since.v = 0;
    last[rhs] = all;
    return since;
}

static bool scrolls(const description_t *description) {
    for (uint8_t layer = 0; layer < LAYERS; layer++)
        if (description->scroll_layers >> layer & 1 && layer_state_is(layer)) return true;
    return false;
}

static report_mouse_t used(report_mouse_t since, bool rhs) {
    static int32_t across[2], along[2];
    const description_t *description = half_description(rhs);
    if (!description) return since;
    if (scrolls(description)) {
        since.h += pointer_steps(&across[rhs], since.x, description->scroll_step);
        since.v += pointer_steps(&along[rhs], -since.y, description->scroll_step);
        since.x = since.y = 0;
    } else if (description->mouse_ms && (since.x || since.y)) {
        set_auto_mouse_timeout(description->mouse_ms);
        wakes_mouse_layer = true;
    }
    return since;
}

report_mouse_t pointing_device_task_combined_kb(report_mouse_t lhs, report_mouse_t rhs) {
    wakes_mouse_layer = false;
    lhs = used(difference(lhs, false), false);
    rhs = used(difference(rhs, true), true);
    return pointing_device_task_combined_user(lhs, rhs);
}

bool auto_mouse_activation(report_mouse_t report) {
    return wakes_mouse_layer;
}

void pointing_device_init_kb(void) {
    set_auto_mouse_enable(true);
    pointing_device_init_user();
}

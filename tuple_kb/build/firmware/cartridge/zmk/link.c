// The description of the cartridge in the rhs, on its way to the lhs, which has the keymap. It goes over ZMK's own link, as input events of
// two made-up types: the rhs says what it has, once a second until the lhs knows it, and sends the bytes the lhs asks for with a behavior.
//
// They come from the pointer's input device, because ZMK only finds the first one that a half passes on. None of them has `sync` set, which
// would send the pointer's news to the computer.
#include <drivers/behavior.h>
#include <zephyr/input/input.h>
#include <zephyr/kernel.h>
#include <zmk/behavior.h>
#include "../core/cartridge.h"
#include "../core/other.h"
#include "zmk.h"

#define HAS_EVENT INPUT_EV_VENDOR_START                         // code: the length, value: the checksum
#define BYTES_EVENT (INPUT_EV_VENDOR_START + 1)                 // code: from where on, value: four bytes, the first one lowest
#define ASK_NODE DT_INST(0, tuple_behavior_cartridge_ask)

#if IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)

#include <zmk/split/central.h>

#define RETRY K_MSEC(500)
#define AFTER_THE_LAST K_MSEC(20)                               // of the events that answer one question

void description_report(void) {}

const description_t *half_description(uint8_t half) {
    return half == LHS ? cartridge_description() : other_description();
}

static void ask(struct k_work *work);
static K_WORK_DELAYABLE_DEFINE(ask_again, ask);

// Also at the end, which tells the rhs that all of it has arrived.
static void ask(struct k_work *work) {
    uint16_t from;
    bool wants = other_wants(&from);
    struct zmk_behavior_binding binding = {.behavior_dev = DEVICE_DT_NAME(ASK_NODE), .param1 = from};
    zmk_split_central_invoke_behavior(0, &binding, (struct zmk_behavior_binding_event){0}, true);
    if (wants) k_work_reschedule(&ask_again, RETRY);
    else k_work_cancel_delayable(&ask_again);
}

static void take_bytes(uint16_t from, uint32_t value) {
    const uint8_t bytes[] = {value, value >> 8, value >> 16, value >> 24};
    other_gave(from, bytes, sizeof(bytes));
}

static void receive(struct input_event *event, void *unused) {
    if (event->type == HAS_EVENT) other_has(event->code, event->value);
    else if (event->type == BYTES_EVENT) take_bytes(event->code, event->value);
    else return;
    k_work_reschedule(&ask_again, AFTER_THE_LAST);
}

INPUT_CALLBACK_DEFINE(DEVICE_DT_GET(DT_NODELABEL(pointer_rhs)), receive, NULL);

#else

#include <zmk/event_manager.h>
#include <zmk/events/split_peripheral_status_changed.h>

#define AT_ONCE 32                                              // bytes for one question
#define SAY_AGAIN K_SECONDS(1)
#define TRIES 30                                                // the lhs may have a firmware that doesn't know of this
#define PATIENCE K_MSEC(10)

static uint8_t tries;
static bool connected;

static void say(struct k_work *work);
static K_WORK_DELAYABLE_DEFINE(say_again, say);

static void send(uint8_t type, uint16_t code, uint32_t value) {
    input_report(DEVICE_DT_GET(DT_INST(0, tuple_cartridge_pointer)), type, code, value, false, PATIENCE);
}

static void say(struct k_work *work) {
    uint16_t length;
    const uint8_t *bytes = cartridge_bytes(&length);
    if (!connected || !tries) return;
    tries--;
    send(HAS_EVENT, length, length ? bytes[6] | bytes[7] << 8 : 0);
    k_work_reschedule(&say_again, SAY_AGAIN);
}

static void start_saying(void) {
    tries = TRIES;
    k_work_reschedule(&say_again, K_NO_WAIT);
}

void description_report(void) {
    static uint8_t known;
    if (cartridge_changes() == known) return;
    known = cartridge_changes();
    start_saying();
}

static int link_changed(const zmk_event_t *event) {
    connected = as_zmk_split_peripheral_status_changed(event)->connected;
    if (connected) start_saying();
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(tuple_link, link_changed);
ZMK_SUBSCRIPTION(tuple_link, zmk_split_peripheral_status_changed);

static uint32_t four_bytes(const uint8_t *bytes, uint16_t left) {
    uint32_t value = 0;
    for (uint8_t i = 0; i < 4 && i < left; i++) value |= (uint32_t)bytes[i] << 8 * i;
    return value;
}

static int asked(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event) {
    uint16_t length, from = binding->param1;
    const uint8_t *bytes = cartridge_bytes(&length);
    if (from >= length) tries = 0;
    for (uint16_t at = from; at < length && at < from + AT_ONCE; at += 4) send(BYTES_EVENT, at, four_bytes(bytes + at, length - at));
    return ZMK_BEHAVIOR_OPAQUE;
}

static const struct behavior_driver_api api = {.binding_pressed = asked};

BEHAVIOR_DT_DEFINE(ASK_NODE, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &api);

#endif

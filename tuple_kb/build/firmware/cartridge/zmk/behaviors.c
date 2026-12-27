// What a cartridge's keys and knobs do: `&cart` and `&cart_turn` in a keymap stand for whatever the description says for that layer. If it
// says nothing, ZMK goes on to the layer below, as it does for `&trans`. Any other behavior in their place, from ZMK Studio for one, wins.
#include <drivers/behavior.h>
#include <stdlib.h>
#include <zephyr/device.h>
#include <zmk/behavior.h>
#include <zmk/behavior_queue.h>
#include <zmk/events/position_state_changed.h>
#include <zmk/keys.h>
#include <zmk/virtual_key_position.h>
#include "../core/hand.h"
#include "zmk.h"

#define KEYBOARD_PAGE 0x07
#define CONSUMER_PAGE 0x0C
#define TAP_MS 5
#define KEYS_NODE DT_INST(0, tuple_behavior_cartridge)
#define TURNS_NODE DT_INST(0, tuple_behavior_cartridge_turn)
#define POSITIONS (MAX_COLUMNS * MAX_ROWS + 1)                  // that every half has for a cartridge: its keys, then its button
#define FIRST_POSITION DT_PROP(KEYS_NODE, first_position)
#define USES(which) DEVICE_DT_NAME(DT_PHANDLE_BY_IDX(KEYS_NODE, uses, which))

static struct zmk_behavior_binding binding_of(effect_t effect) {
    struct zmk_behavior_binding binding = {.param1 = effect.value};
    switch (effect.kind) {
    case EFFECT_KEY:
        binding.behavior_dev = USES(0);
        binding.param1 = (uint32_t)(effect.value >> 8) << 24 | KEYBOARD_PAGE << 16 | (effect.value & 0xFF);       // modifiers first
        break;
    case EFFECT_CONSUMER:
        binding.behavior_dev = USES(0);
        binding.param1 |= CONSUMER_PAGE << 16;
        break;
    case EFFECT_MOUSE:
        binding.behavior_dev = USES(1);
        binding.param1 = BIT(effect.value);
        break;
    case EFFECT_LAYER:
        binding.behavior_dev = USES(2);
        break;
    default:                                                    // nothing
        break;
    }
    return binding;
}

static effect_t effect_of(uint8_t half, uint8_t layer, uint8_t slot) {
    const description_t *description = half_description(half);
    return description ? description_effect(description, layer, slot, half == RHS) : (effect_t){EFFECT_BELOW};
}

// ---- the keys

typedef struct {
    bool down;
    int layer;                                                  // that it was pressed in
    struct zmk_behavior_binding does;                           // no behavior: nothing
} held_t;

static held_t held[2 * POSITIONS];                              // the cartridge may be gone, or another one, when the key is released

static uint8_t slot_of(uint8_t half, uint8_t key) {
    const description_t *description = half_description(half);
    if (key == POSITIONS - 1) return SLOT_BUTTON;
    return description ? description_slot(description, key / MAX_COLUMNS, key % MAX_COLUMNS) : NO_SLOT;
}

static int pressed(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event) {
    uint32_t key = event.position - FIRST_POSITION;
    if (key >= ARRAY_SIZE(held)) return ZMK_BEHAVIOR_OPAQUE;
    uint8_t half = key / POSITIONS;
    effect_t effect = effect_of(half, event.layer, slot_of(half, key % POSITIONS));
    if (effect.kind == EFFECT_BELOW) return ZMK_BEHAVIOR_TRANSPARENT;
    held[key] = (held_t){true, event.layer, binding_of(effect)};
    if (held[key].does.behavior_dev) zmk_behavior_invoke_binding(&held[key].does, event, true);
    return ZMK_BEHAVIOR_OPAQUE;
}

static int released(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event) {
    uint32_t key = event.position - FIRST_POSITION;
    if (key >= ARRAY_SIZE(held) || !held[key].down || held[key].layer != event.layer) return ZMK_BEHAVIOR_TRANSPARENT;
    if (held[key].does.behavior_dev) zmk_behavior_invoke_binding(&held[key].does, event, false);
    held[key].down = false;
    return ZMK_BEHAVIOR_OPAQUE;
}

static const struct behavior_driver_api keys_api = {
    .binding_pressed = pressed,
    .binding_released = released,
#if IS_ENABLED(CONFIG_ZMK_BEHAVIOR_METADATA)
    .get_parameter_metadata = zmk_behavior_get_empty_param_metadata,
#endif
};

BEHAVIOR_DT_DEFINE(KEYS_NODE, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &keys_api);

// ---- the knobs

static int8_t turns[2 * MAX_KNOBS];

static int take_turn(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event, const struct zmk_sensor_config *config,
                     size_t size, const struct zmk_sensor_channel_data *data) {
    turns[ZMK_SENSOR_POSITION_FROM_VIRTUAL_KEY_POSITION(event.position) % ARRAY_SIZE(turns)] = data[0].value.val1;
    return 0;
}

static int turn(struct zmk_behavior_binding *binding, struct zmk_behavior_binding_event event, enum behavior_sensor_binding_process_mode mode) {
    uint8_t knob = ZMK_SENSOR_POSITION_FROM_VIRTUAL_KEY_POSITION(event.position) % ARRAY_SIZE(turns);
    int8_t detents = turns[knob];
    if (mode != BEHAVIOR_SENSOR_BINDING_PROCESS_MODE_TRIGGER || !detents) return ZMK_BEHAVIOR_TRANSPARENT;
    effect_t effect = effect_of(knob / MAX_KNOBS, event.layer, SLOT_KNOBS + 2 * (knob % MAX_KNOBS) + (detents > 0));
    if (effect.kind == EFFECT_BELOW) return ZMK_BEHAVIOR_TRANSPARENT;
    struct zmk_behavior_binding does = binding_of(effect);
    if (effect.kind == EFFECT_KEY && !is_mod(KEYBOARD_PAGE, effect.value & 0xFF)) hand_turns(abs(detents));
    event.source = ZMK_POSITION_STATE_CHANGE_SOURCE_LOCAL;
    for (int8_t i = 0; does.behavior_dev && i < abs(detents); i++) {
        zmk_behavior_queue_add(&event, does, true, TAP_MS);
        zmk_behavior_queue_add(&event, does, false, 0);
    }
    return ZMK_BEHAVIOR_OPAQUE;
}

static const struct behavior_driver_api turns_api = {
    .sensor_binding_accept_data = take_turn,
    .sensor_binding_process = turn,
#if IS_ENABLED(CONFIG_ZMK_BEHAVIOR_METADATA)
    .get_parameter_metadata = zmk_behavior_get_empty_param_metadata,
#endif
};

BEHAVIOR_DT_DEFINE(TURNS_NODE, NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &turns_api);

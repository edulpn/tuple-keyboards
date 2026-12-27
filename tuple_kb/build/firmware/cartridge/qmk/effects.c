// What a cartridge's keys and knobs do: CARTRIDGE in a keymap stands for whatever the description says for that layer.
#include QMK_KEYBOARD_H
#include "keymap_introspection.h"
#include "qmk.h"

#define KEYS (MAX_COLUMNS * MAX_ROWS + 1)               // that every half has for a cartridge: its keys, then its button
#define OWN_COLUMNS (MATRIX_COLS - MAX_COLUMNS)         // the half's

static uint16_t keycode_of_consumer(uint16_t usage) {
    static const uint16_t known[][2] = {
        {0xE2, KC_MUTE}, {0xE9, KC_VOLU}, {0xEA, KC_VOLD}, {0xCD, KC_MPLY}, {0xB5, KC_MNXT}, {0xB6, KC_MPRV}, {0x6F, KC_BRIU},
        {0x70, KC_BRID}};
    for (uint8_t i = 0; i < ARRAY_SIZE(known); i++)
        if (known[i][0] == usage) return known[i][1];
    return KC_NO;
}

// HID has a bit for each modifier, left ones first. QMK has one for each kind, and a fifth that makes them all right ones.
static uint16_t keycode_of_key(uint16_t value) {
    uint8_t modifiers = value >> 8, right = modifiers >> 4;
    return (right ? 0x10 | right : modifiers) << 8 | (value & 0xFF);
}

static uint16_t keycode_of(effect_t effect) {
    switch (effect.kind) {
        case EFFECT_BELOW: return KC_TRNS;
        case EFFECT_KEY: return keycode_of_key(effect.value);
        case EFFECT_CONSUMER: return keycode_of_consumer(effect.value);
        case EFFECT_MOUSE: return MS_BTN1 + effect.value;
        case EFFECT_LAYER: return MO(effect.value);
        default: return KC_NO;
    }
}

static uint16_t keycode_at(bool rhs, uint8_t layer, uint8_t slot) {
    const description_t *description = half_description(rhs);
    return description ? keycode_of(description_effect(description, layer, slot, rhs)) : KC_TRNS;
}

static uint8_t slot_at(bool rhs, uint8_t row, uint8_t column) {
    const description_t *description = half_description(rhs);
    if (column < OWN_COLUMNS) return SLOT_BUTTON;
    return description ? description_slot(description, row, column - OWN_COLUMNS) : NO_SLOT;
}

// When a key is released, QMK asks once more what it is, and the cartridge may be gone by then, or another one: it is what it was.
static uint16_t remembered(bool rhs, uint8_t layer, uint8_t row, uint8_t column, bool pressed) {
    static uint16_t were[2][KEYS][LAYERS];
    if (layer >= LAYERS) return KC_TRNS;
    uint8_t key = column < OWN_COLUMNS ? KEYS - 1 : row * MAX_COLUMNS + column - OWN_COLUMNS;
    uint16_t *was = &were[rhs][key][layer];
    if (pressed) *was = keycode_at(rhs, layer, slot_at(rhs, row, column));
    return *was;
}

uint16_t keycode_at_keymap_location(uint8_t layer, uint8_t row, uint8_t column) {
    uint16_t keycode = keycode_at_keymap_location_raw(layer, row, column);
    if (keycode != CARTRIDGE) return keycode;
    bool rhs = row >= MATRIX_ROWS / 2;
    return remembered(rhs, layer, row % (MATRIX_ROWS / 2), column, matrix_is_on(row, column));
}

uint16_t keycode_at_encodermap_location(uint8_t layer, uint8_t knob, bool clockwise) {
    uint16_t keycode = keycode_at_encodermap_location_raw(layer, knob, clockwise);
    if (keycode != CARTRIDGE) return keycode;
    return keycode_at(knob >= MAX_KNOBS, layer, SLOT_KNOBS + 2 * (knob % MAX_KNOBS) + clockwise);
}

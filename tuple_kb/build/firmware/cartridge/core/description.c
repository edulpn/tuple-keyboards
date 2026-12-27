// See description.h.
#include "description.h"
#include <string.h>
#include "chip.h"

enum { TAG_NAME = 1, TAG_KEYS, TAG_BUTTON, TAG_KNOB, TAG_AXIS, TAG_SENSOR, TAG_REGISTERS, TAG_POINTER, TAG_LIGHTS, TAG_LAYER };
enum { EFFECT_SIZE = 3 };

static uint16_t number(const uint8_t *bytes) {
    return bytes[0] | bytes[1] << 8;
}

static uint16_t crc16(uint16_t crc, const uint8_t *bytes, uint16_t count) {         // CRC-16/CCITT-FALSE
    while (count--) {
        crc ^= *bytes++ << 8;
        for (uint8_t bit = 0; bit < 8; bit++) crc = crc & 0x8000 ? crc << 1 ^ 0x1021 : crc << 1;
    }
    return crc;
}

uint16_t description_length(const uint8_t *header) {
    return number(header + 4);
}

description_error_t description_check_header(const uint8_t *header) {
    if (header[0] != 'T' || header[1] != 'C') return DESCRIPTION_BLANK;
    if (header[2] != DESCRIPTION_FORMAT) return DESCRIPTION_NEWER;
    uint16_t length = description_length(header);
    return length < DESCRIPTION_HEADER || length > DESCRIPTION_MAX ? DESCRIPTION_DAMAGED : DESCRIPTION_GOOD;
}

// Every line has one use.
static bool claim(uint8_t *used, uint8_t line) {
    if (line >= LINES || *used & 1 << line) return false;
    *used |= 1 << line;
    return true;
}

static description_error_t parse_keys(const uint8_t *data, uint8_t length, description_t *into, uint8_t *used) {
    if (length < 1 || into->column_count) return DESCRIPTION_WRONG;
    uint8_t columns = data[0], rows = length - 1 - columns, rows_used = 0;
    if (!columns || columns > MAX_COLUMNS || columns >= length - 1 || rows > MAX_ROWS) return DESCRIPTION_WRONG;
    for (uint8_t i = 0; i < columns; i++) {
        if (!claim(used, data[1 + i])) return DESCRIPTION_WRONG;
        into->columns[i] = data[1 + i];
    }
    for (uint8_t i = 0; i < rows; i++) {
        uint8_t row = data[1 + columns + i];
        if (row >= MAX_ROWS || rows_used & 1 << row) return DESCRIPTION_WRONG;
        rows_used |= 1 << row;
        into->rows[i] = row;
    }
    into->column_count = columns;
    into->row_count = rows;
    return DESCRIPTION_GOOD;
}

static description_error_t parse_knob(const uint8_t *data, uint8_t length, description_t *into, uint8_t *used) {
    if (length < 4 || into->knob_count == MAX_KNOBS || !data[2] || data[2] > 100) return DESCRIPTION_WRONG;
    if (!claim(used, data[0]) || !claim(used, data[1])) return DESCRIPTION_WRONG;
    into->knobs[into->knob_count++] = (knob_t){.a = data[0], .b = data[1], .steps = data[2], .pull_ups = data[3]};
    return DESCRIPTION_GOOD;
}

static description_error_t parse_axis(const uint8_t *data, uint8_t length, description_t *into, uint8_t *used) {
    if (length < 5 || into->axis_count == MAX_AXES || data[0] > LINE_GPIO2) return DESCRIPTION_WRONG;
    if (data[1] >= MOVES) return DESCRIPTION_NEWER;
    if (number(data + 3) > MAX_SPEED) return DESCRIPTION_WRONG;
    if (!claim(used, data[0])) return DESCRIPTION_WRONG;
    into->axes[into->axis_count++] = (axis_t){.line = data[0], .moves = data[1], .reversed = data[2], .speed = number(data + 3)};
    return DESCRIPTION_GOOD;
}

static description_error_t parse_sensor(const uint8_t *data, uint8_t length, description_t *into, uint8_t *used) {
    if (!length || into->sensor.kind || !data[0]) return DESCRIPTION_WRONG;
    if (data[0] >= SENSORS) return DESCRIPTION_NEWER;
    if (length < 7 || data[1] > 3) return DESCRIPTION_WRONG;
    if (number(data + 2) > MAX_SPEED) return DESCRIPTION_WRONG;
    static const uint8_t lines[SENSORS] = {[SENSOR_PMW3610] = (1 << LINES) - 1, [SENSOR_IQS5XX] = 1 << LINE_GPIO1 | 1 << LINE_GPIO2};
    if (*used & lines[data[0]]) return DESCRIPTION_WRONG;
    *used |= lines[data[0]];
    into->sensor.kind = data[0];
    into->sensor.turn = data[1];
    into->sensor.speed = number(data + 2);
    into->sensor.cpi = number(data + 4);
    into->sensor.gestures = data[6];
    return DESCRIPTION_GOOD;
}

static description_error_t parse_pointer(const uint8_t *data, uint8_t length, description_t *into) {
    if (length < 5 || !number(data)) return DESCRIPTION_WRONG;
    into->scroll_step = number(data);
    into->scroll_layers = data[2];
    into->typing_ms = number(data + 3);
    return DESCRIPTION_GOOD;
}

static description_error_t parse_layer(const uint8_t *data, uint8_t length, description_t *into) {
    if (length < 1 || data[0] >= LAYERS || (length - 1) % EFFECT_SIZE) return DESCRIPTION_WRONG;
    for (const uint8_t *effect = data + 1; effect < data + length; effect += EFFECT_SIZE) {
        if (effect[0] >= EFFECTS) return DESCRIPTION_NEWER;
        if (effect[0] == EFFECT_LAYER && number(effect + 1) >= LAYERS) return DESCRIPTION_WRONG;
        if (effect[0] == EFFECT_MOUSE && number(effect + 1) > 4) return DESCRIPTION_WRONG;
    }
    into->layers[data[0]] = data + 1;
    into->layer_effects[data[0]] = (length - 1) / EFFECT_SIZE;
    return DESCRIPTION_GOOD;
}

static description_error_t parse_record(uint8_t tag, const uint8_t *data, uint8_t length, description_t *into, uint8_t *used) {
    switch (tag) {
        case TAG_NAME:
            into->name = (const char *)data;
            into->name_length = length;
            return DESCRIPTION_GOOD;
        case TAG_KEYS: return parse_keys(data, length, into, used);
        case TAG_BUTTON: into->button = true; return DESCRIPTION_GOOD;
        case TAG_KNOB: return parse_knob(data, length, into, used);
        case TAG_AXIS: return parse_axis(data, length, into, used);
        case TAG_SENSOR: return parse_sensor(data, length, into, used);
        case TAG_REGISTERS:
            if (!length || data[0] == CHIP_ADDRESS) return DESCRIPTION_WRONG;       // it would write into the description itself
            into->sensor.registers = data;
            into->sensor.registers_length = length;
            return DESCRIPTION_GOOD;
        case TAG_POINTER: return parse_pointer(data, length, into);
        case TAG_LIGHTS: into->lights = length ? data[0] : 0; return DESCRIPTION_GOOD;
        case TAG_LAYER: return parse_layer(data, length, into);
        default: return DESCRIPTION_GOOD;                   // from a later version, and it can be left out
    }
}

description_error_t description_parse(const uint8_t *bytes, uint16_t length, description_t *into) {
    description_error_t error = description_check_header(bytes);
    if (error) return error;
    if (length != description_length(bytes)) return DESCRIPTION_DAMAGED;
    if (crc16(crc16(0xFFFF, bytes, 6), bytes + DESCRIPTION_HEADER, length - DESCRIPTION_HEADER) != number(bytes + 6)) return DESCRIPTION_DAMAGED;
    *into = (description_t){.scroll_step = 1};
    uint8_t used = 0;
    for (uint16_t at = DESCRIPTION_HEADER; at < length; at += 2 + bytes[at + 1]) {
        if (at + 2 > length || at + 2 + bytes[at + 1] > length) return DESCRIPTION_WRONG;
        error = parse_record(bytes[at], bytes + at + 2, bytes[at + 1], into, &used);
        if (error) return error;
    }
    return into->sensor.kind == SENSOR_REGISTERS && !into->sensor.registers ? DESCRIPTION_WRONG : DESCRIPTION_GOOD;
}

uint8_t description_slot(const description_t *description, uint8_t row, uint8_t column) {
    for (uint8_t i = 0; column < description->column_count && i < description->row_count; i++)
        if (description->rows[i] == row) return i * description->column_count + column;
    return NO_SLOT;
}

// Where a slot's effect is in a layer's record: the keys, the button, the knobs.
static int16_t place(const description_t *description, uint8_t slot, bool turned) {
    uint8_t keys = description->column_count * description->row_count, before = keys + description->button;
    if (slot < SLOT_BUTTON) return slot >= keys ? -1 : turned ? keys - 1 - slot : slot;
    if (slot == SLOT_BUTTON) return description->button ? keys : -1;
    uint8_t knob = (slot - SLOT_KNOBS) / 2, direction = (slot - SLOT_KNOBS) % 2;
    if (knob >= description->knob_count) return -1;
    return before + 2 * (turned ? description->knob_count - 1 - knob : knob) + direction;
}

effect_t description_effect(const description_t *description, uint8_t layer, uint8_t slot, bool turned) {
    int16_t at = slot < SLOTS && layer < LAYERS ? place(description, slot, turned) : -1;
    if (at < 0 || at >= description->layer_effects[layer]) return (effect_t){EFFECT_BELOW, 0};
    const uint8_t *effect = description->layers[layer] + at * EFFECT_SIZE;
    return (effect_t){effect[0], number(effect + 1)};
}

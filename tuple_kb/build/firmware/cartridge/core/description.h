// A cartridge's description, as it is in its memory chip: a header, then records. docs/module-description.md has the format.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "port.h"

#define DESCRIPTION_MAX 1024                // bytes, header included
#define DESCRIPTION_HEADER 8
#define DESCRIPTION_FORMAT 1

#define MAX_COLUMNS 6
#define MAX_ROWS 5
#define MAX_KNOBS 3
#define MAX_AXES 2
#define MAX_SPEED 1000                      // percent
#define NO_SLOT 0xFF

// Everything a cartridge can have pressed or turned has a slot. Two for every knob: turned left, turned right.
enum { SLOT_BUTTON = MAX_COLUMNS * MAX_ROWS, SLOT_KNOBS, SLOTS = SLOT_KNOBS + 2 * MAX_KNOBS };

enum { LAYER_BASE, LAYER_FN, LAYER_SYSTEM, LAYERS };

typedef enum { EFFECT_BELOW, EFFECT_NOTHING, EFFECT_KEY, EFFECT_CONSUMER, EFFECT_MOUSE, EFFECT_LAYER, EFFECTS } effect_kind_t;

// EFFECT_KEY: a HID keyboard usage in the lower byte, HID modifier bits in the upper one. EFFECT_CONSUMER: a HID consumer usage.
// EFFECT_MOUSE: a button, from 0. EFFECT_LAYER: the layer that is on while it is held.
typedef struct {
    effect_kind_t kind;
    uint16_t value;
} effect_t;

typedef struct {
    line_t a, b;
    uint8_t steps;                          // of its signals, per detent
    bool pull_ups;                          // its board has some
} knob_t;

typedef enum { MOVES_X, MOVES_Y, SCROLLS_X, SCROLLS_Y, MOVES } moves_t;

typedef struct {
    line_t line;
    moves_t moves;
    uint16_t speed;                         // percent
    bool reversed;
} axis_t;

typedef enum { SENSOR_NONE, SENSOR_PMW3610, SENSOR_IQS5XX, SENSOR_REGISTERS, SENSORS } sensor_kind_t;
enum { SENSOR_TAPS = 1, SENSOR_HOLDS = 2 };       // a tap clicks; a finger that rests holds the button, to drag

typedef struct {
    sensor_kind_t kind;
    uint8_t turn;                           // quarter turns clockwise, as it is mounted
    uint16_t speed;                         // percent
    uint16_t cpi;                           // PMW3610 only
    uint8_t gestures;                       // IQS5xx only: SENSOR_TAPS, SENSOR_HOLDS
    const uint8_t *registers;               // SENSOR_REGISTERS only: its record
    uint8_t registers_length;
} sensor_t;

typedef struct {
    const char *name;                       // not terminated
    uint8_t name_length;
    uint8_t column_count, row_count, knob_count, axis_count, lights;
    line_t columns[MAX_COLUMNS];
    uint8_t rows[MAX_ROWS];
    bool button;
    knob_t knobs[MAX_KNOBS];
    axis_t axes[MAX_AXES];
    sensor_t sensor;
    int16_t scroll_step;                    // counts of the sensor; less than 0: it scrolls the other way round
    uint8_t scroll_layers;                  // a bit for each layer in which moving scrolls
    uint16_t typing_ms;                     // how long after a key it is left alone, as the hand may only have brushed it
    const uint8_t *layers[LAYERS];
    uint8_t layer_effects[LAYERS];
} description_t;

typedef enum {
    DESCRIPTION_GOOD,
    DESCRIPTION_BLANK,                      // the chip has never been written
    DESCRIPTION_NEWER,                      // it uses something that this firmware doesn't know
    DESCRIPTION_DAMAGED,                    // the checksum is wrong
    DESCRIPTION_WRONG,                      // it contradicts itself, or asks for what no cartridge has
} description_error_t;

description_error_t description_check_header(const uint8_t *header);
uint16_t description_length(const uint8_t *header);                     // header included

// `into` keeps pointing into `bytes`.
description_error_t description_parse(const uint8_t *bytes, uint16_t length, description_t *into);

// The slot of a key, by its place in the matrix: the row is the half's, the column one of the cartridge's.
uint8_t description_slot(const description_t *description, uint8_t row, uint8_t column);

// What a slot does. A turned cartridge has its keys and knobs in the opposite order, as the user sees them.
effect_t description_effect(const description_t *description, uint8_t layer, uint8_t slot, bool turned);

// What a user sets by keys, for each pointing module on each half: how fast it moves and scrolls, which way it scrolls, and at what angle
// the hand meets it. It is stored by the half that talks to the computer.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "sensors.h"

// The order of the keymap's names for them, in `keycodes.py`
typedef enum { SLOWER, FASTER, SCROLL_SLOWER, SCROLL_FASTER, TURN_LEFT, TURN_RIGHT, FLIP_SCROLL, RESET_TUNING, IGNORE_TYPING, TUNES } tune_t;

typedef struct {
    int8_t speed, scroll;                   // steps up or down from what the module starts with
    int8_t angle;                           // steps clockwise
    bool flipped;                           // it scrolls the other way round
    bool eager;                             // it doesn't keep still while somebody types
} tuning_t;

enum { LHS, RHS };

// By half and by what is on it, so that a module that comes back finds its own. The first of each is for no module
extern tuning_t tuning[2][SENSORS];

void tuning_change(tuning_t *of, tune_t what);
uint16_t tuning_percent(int8_t steps);

// All of it, to be stored
#define TUNING_SIZE (2 * (SENSORS - 1))
void tuning_pack(uint16_t into[TUNING_SIZE]);
void tuning_unpack(const uint16_t packed[TUNING_SIZE]);

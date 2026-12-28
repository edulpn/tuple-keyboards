// What a user sets by keys, for the pointing module of each half: how fast it moves and scrolls, which way it scrolls, and at what angle
// the hand meets it. It is stored by the half that talks to the computer.
#pragma once
#include <stdbool.h>
#include <stdint.h>

// The order of the keymap's names for them, in `keycodes.py`
typedef enum { SLOWER, FASTER, SCROLL_SLOWER, SCROLL_FASTER, TURN_LEFT, TURN_RIGHT, FLIP_SCROLL, RESET_TUNING, IGNORE_TYPING, TUNES } tune_t;

typedef struct {
    int8_t speed, scroll;                   // steps up or down from what the module starts with
    int8_t angle;                           // steps clockwise
    bool flipped;                           // it scrolls the other way round
    bool eager;                             // it doesn't keep still while somebody types
} tuning_t;

extern tuning_t tuning[2];                  // by half

void tuning_change(uint8_t half, tune_t what);
uint16_t tuning_percent(int8_t steps);

// All of it in one number, 0 if nothing was set
uint32_t tuning_packed(void);
void tuning_unpack(uint32_t packed);

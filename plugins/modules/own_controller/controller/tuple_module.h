// The module's side of a Tuple module with a controller of its own: plain C, for any controller that can be an I2C target. Its program calls
// the first group when something happens, and its I2C interrupts call the second. own.h, from the keyboard's firmware, is the protocol.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "own.h"

void tuple_moves(int16_t x, int16_t y);         // the pointer, to the right and towards the user
void tuple_scrolls(int16_t h, int16_t v);       // to the right and away from the user, 4 for each step
void tuple_clicks(int8_t clockwise);            // of a knob
void tuple_button(uint8_t button, bool down);   // of the mouse: 0 left, 1 right, 2 middle, 3 back
void tuple_key(uint8_t key, bool down);         // 0 to 7. The keyboard's keymap says what they do

uint8_t tuple_layer(void);                      // what the keyboard has said
bool tuple_caps(void);
bool tuple_lit(void);                           // if not, a screen should be dark
bool tuple_turned(void);                        // the module is in the right half: turn all of the above by half a turn

void tuple_begins(void);                        // the keyboard wants to read: its first byte comes next
uint8_t tuple_next(void);                       // which is this
void tuple_told(const uint8_t *data, uint8_t count);        // it has written that. What it writes before a read is one byte, 0
bool tuple_has_news(void);                      // hold GPIO1 low while this says so, and let go of it otherwise: never drive it high

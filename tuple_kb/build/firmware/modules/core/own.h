// A module with a controller of its own, on I2C: a touchscreen, or whatever somebody makes of it. It says what it does in the terms below,
// and is told what a screen would show, so it needs no firmware here that knows it. docs/own-controller.md is about how to make one.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define OWN_ADDRESS 0x54
#define OWN_MAGIC 0x54
#define OWN_KEYS 8

// What it answers to a read. All that moves is a count that goes round and is never set back, so a read that fails loses nothing.
// GPIO1 is low from when any of it changes until all of it has been read
enum {
    OWN_ID,                                 // OWN_MAGIC
    OWN_FLAGS,                              // OWN_NEW
    OWN_BUTTONS,                            // the mouse's that are down, a bit each: left, right, middle, back
    OWN_PRESSED,                            // its keys that are down, a bit each
    OWN_X, OWN_Y = 6,                       // the pointer: two bytes each, the lower one first. To the right, and towards the user
    OWN_H = 8, OWN_V = 10,                  // the wheel: to the right, and away from the user, 4 for each step
    OWN_CLICKS = 12,                        // a knob's: clockwise
    OWN_LENGTH
};
#define OWN_NEW 1                           // it has just started, and was told nothing yet

// What it is told, whenever it changes or it is new
enum {
    OWN_TOLD_LAYER,                         // from 0 up
    OWN_TOLD_FLAGS,
    OWN_TOLD_LENGTH
};
#define OWN_CAPS 1                          // caps lock is on
#define OWN_LIT 2                           // somebody types or has just done so: without this a screen should be dark
#define OWN_TURNED 4                        // it is in the right half, turned by half a turn. It says all of the above as the user sees it

void own_start(bool on_rhs);
void own_show(uint8_t layer, bool caps);
void own_light(bool on);
void own_task(void);
uint16_t own_rest(void);
uint8_t own_keys(void);
int8_t own_take(void);                      // clicks since this was asked last
void own_sleep(void);

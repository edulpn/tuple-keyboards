// What the files in this folder have for each other.
#pragma once
#include <zephyr/input/input.h>
#include <zephyr/kernel.h>
#include "../core/bay.h"
#include "../core/pointer.h"

#define MODULE DT_INST(0, tuple_module)

#define AGAIN K_MSEC(5)                     // when to try once more

void module_look(void);                     // there is something new to do for the module in this half
void tell_turn(uint8_t which, int8_t clicks);

#define SENSOR_EVENT INPUT_REL_MISC         // what moves the other half's pointer, a sensor_t

#define BUTTON_HELD_MS 200                  // how often to say that one is still down: the other half lets go of one that it no longer hears of

// Passes on how far something has gone in all, as an input device of Zephyr's. False: some of it is still to be told, as
// the last report is on its way or its queue was full.
bool tell(pointer_t all);

// The same on the half that talks to the computer, after it was turned into what the computer gets.
bool tell_used(uint8_t half, pointer_t all);

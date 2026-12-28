// What the files in this folder have for each other.
#pragma once
#include "../core/pointer.h"

#define MODULE DT_INST(0, tuple_pointing)

// Passes on how far something has gone in all, as an input device of Zephyr's.
void tell(pointer_t all);

// The same on the half that talks to the computer, after it was turned into what the computer gets.
void tell_used(uint8_t half, pointer_t all);

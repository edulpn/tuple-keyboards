// What the files in this folder have for each other.
#pragma once
#include <zephyr/kernel.h>
#include "../core/pointer.h"

#define MODULE DT_INST(0, tuple_pointing)

#define AGAIN K_MSEC(5)                     // when to try once more

// Passes on how far something has gone in all, as an input device of Zephyr's. False: some of it is still to be told, as
// the last report is on its way or its queue was full.
bool tell(pointer_t all);

// The same on the half that talks to the computer, after it was turned into what the computer gets.
bool tell_used(uint8_t half, pointer_t all);

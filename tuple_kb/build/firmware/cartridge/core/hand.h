// Whether the hand on a pointer means it. Used by the half that talks to the computer, as only that one knows the keys of both.
#pragma once
#include <stdbool.h>
#include <stdint.h>

void hand_types(void);                      // a key that writes something has just been pressed
bool hand_is_typing(uint16_t ms);           // one was, within that time

// Whether a half's pointer went far enough, without a break, to be more than a nudge: only then does it switch the mouse layer on.
bool hand_points(uint8_t half, int32_t x, int32_t y);

// Whether somebody types, as a hand on the keys can brush a pointer. Used by the half that talks to the computer, as only that one knows the keys of both.
#pragma once
#include <stdbool.h>
#include <stdint.h>

void hand_turns(uint8_t keys);               // a knob will press so many keys that would otherwise look like typing
void hand_types(void);                      // a key that writes something has just been pressed
bool hand_is_typing(uint16_t ms);           // one was, within that time

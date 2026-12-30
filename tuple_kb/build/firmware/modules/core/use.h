// What the movements of both halves' pointing modules do. For the half that talks to the computer: only that one knows the layers and all
// the keys.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "pointer.h"
#include "tuning.h"

typedef struct {
    uint32_t layers;                        // a bit for each one that is on
    uint8_t held;                           // the mouse buttons, whether keys or taps
} keys_t;

// What has happened between two reports of a half. Its buttons are those of the later one.
pointer_t use_since(pointer_t before, pointer_t now);

// That, as the computer gets it: the wheel in whole steps
pointer_t use(uint8_t half, pointer_t since, keys_t keys);

// A key that is a layer while it is held, and something else when it is tapped, goes down or up. A firmware takes up to 0.4 s to decide
// which it is, and the pointer doesn't wait for that: it already does what it does in that layer.
void use_hold(uint8_t layer, bool down);
// Whether it has scrolled since such a key went down, by more than a touch. Then the key was held, however short that was, and means nothing else.
bool use_has_scrolled(void);

// The layers of those keys that are down.
uint32_t use_held(void);

// Another key goes down that is a mouse button in one of these layers. If the first one isn't decided yet, the firmware keeps this one back.
// So nothing moves or scrolls until that is known, and then a drag begins with all that came meanwhile.
void use_press_button(void);
bool use_is_waiting(void);                  // `use` still has something to say then, also if nothing moves any more

// Changes the settings of the module that was moved last.
void use_tune(tune_t what);

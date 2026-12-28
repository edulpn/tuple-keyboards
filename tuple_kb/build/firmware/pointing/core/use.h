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

// A key that is a layer while it is held, and something else when it is tapped, goes down or up. A firmware takes a fifth of a second to
// decide which it is, and the pointer doesn't wait for that: it already does what it does in that layer.
void use_hold(uint8_t layer, bool down);
// Whether it has scrolled since such a key went down, by more than a touch. Then the key was held, however short that was, and means nothing else.
bool use_has_scrolled(void);

// Changes the settings of the module that was moved last.
void use_tune(tune_t what);

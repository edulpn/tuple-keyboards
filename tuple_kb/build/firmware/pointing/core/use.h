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

// Changes the settings of the module that was moved last.
void use_tune(tune_t what);

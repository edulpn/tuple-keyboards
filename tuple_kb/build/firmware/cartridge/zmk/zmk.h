// What the files in this folder have for each other.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "../core/description.h"

#define HALF DT_INST(0, tuple_half)
#define ON_RHS DT_PROP(HALF, turned)

enum { LHS, RHS };

// The description of the cartridge in either half, or NULL: only the half that talks to the computer knows both.
const description_t *half_description(uint8_t half);

void knob_report(uint8_t knob, int8_t detents);
void pointer_report(void);
void description_report(void);

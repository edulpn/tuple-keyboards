// What the files in this folder have for each other.
#pragma once
#include "quantum.h"
#include "../core/description.h"

// The description of the cartridge in either half, or NULL: only the half that talks to the computer knows both.
const description_t *half_description(bool rhs);

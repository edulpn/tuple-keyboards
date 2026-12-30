// The code that a module with a controller of its own gets, and that controller when it starts again.
#include "tuple_module.c"

void own_module_restarts(void);             // bench.h has a `now` of its own
void own_module_moves_half(bool second);
void own_module_restarts(void) {
    for (uint8_t i = 0; i < OWN_LENGTH; i++) now[i] = 0;
    for (uint8_t i = 0; i < OWN_TOLD_LENGTH; i++) told[i] = 0;
    now[OWN_ID] = OWN_MAGIC;
    now[OWN_FLAGS] = OWN_NEW;
    news = true;
}

// What an interrupt sees that comes while its program counts 1 to the right, after 255: the first byte has changed, the second not yet
void own_module_moves_half(bool second) {
    if (!second) now[OWN_X] = 0;
    else now[OWN_X + 1]++;
    counting = !second;
    news = true;
}

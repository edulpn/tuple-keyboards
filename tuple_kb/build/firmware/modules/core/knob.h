// A module's knob: two contacts on GPIO1 and GPIO2 that open and close in turn, with pull-ups on the module.
#pragma once
#include <stdbool.h>
#include <stdint.h>

void knob_start(uint8_t steps);             // changes of the contacts from one click to the next: 2 or 4
void knob_task(void);                       // often enough to see every one of them
int8_t knob_take(void);                     // clicks since it was asked last, clockwise ones above 0
uint8_t knob_lines(bool high);              // a bit for each line that would have changed if it is high, or low

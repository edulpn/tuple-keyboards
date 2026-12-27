// The cartridge's knobs: two contacts each that open and close in turn.
#pragma once
#include <stdint.h>
#include "description.h"

void knobs_start(const description_t *description);
void knobs_stop(void);
void knobs_sleep(void);                     // a contact that is closed draws current through its pull-up
uint8_t knobs_lines(void);                  // a bit for each line of a knob
void knobs_task(void);                      // often enough to see every change of a contact
int8_t knobs_take(uint8_t knob);            // detents since the last time it was asked, clockwise ones above 0

// The cartridge's knobs: two contacts each that open and close in turn.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "description.h"

void knobs_start(const description_t *description);
void knobs_stop(void);
void knobs_sleep(void);                     // a contact that is closed draws current through its pull-up
uint8_t knobs_lines(void);                  // a bit for each line of a knob
bool knobs_task(void);                      // often enough to see every change of a contact; true: there are detents to confirm
void knobs_confirm(void);                   // they were real, and not contacts that opened because the cartridge went
int8_t knobs_take(uint8_t knob);            // confirmed detents since the last time it was asked, clockwise ones above 0

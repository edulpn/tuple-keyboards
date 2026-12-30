// A module's keys: each closes a line of its own to ground. Or its switches, which stay as they are put.
#pragma once
#include <stdint.h>
#include "port.h"

void contacts_start(const line_t *lines, uint8_t count, bool own_pulls, bool counts_open);     // whether it is on while it is open
void contacts_task(void);
uint8_t contacts_on(void);                  // a bit for each
uint8_t contacts_lines(bool high);          // a bit for each line whose key would have changed if it is high, or low
uint16_t contacts_rest(void);

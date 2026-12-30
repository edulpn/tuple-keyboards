// A module's keys: each closes a line of its own to ground.
#pragma once
#include <stdint.h>
#include "port.h"

void contacts_start(const line_t *lines, uint8_t count);
void contacts_task(void);
uint8_t contacts_closed(void);              // a bit for each
uint8_t contacts_lines(void);
uint16_t contacts_rest(void);

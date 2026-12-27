// The cartridge in this half: notices that one is put in, taken out or changed for another, and runs what its description says.
//
// The firmware calls cartridge_init once, and cartridge_task about every millisecond, or after cartridge_rest and whenever a line of
// cartridge_lines changes. One controller has one cartridge, so there is nothing to pass around.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "description.h"

typedef enum {
    CARTRIDGE_NONE,
    CARTRIDGE_READING,
    CARTRIDGE_RUNNING,
    CARTRIDGE_BLANK,                        // and so on: what is wrong with its description
    CARTRIDGE_NEWER,
    CARTRIDGE_DAMAGED,
    CARTRIDGE_WRONG,
} cartridge_state_t;

void cartridge_init(bool turned);           // whether a cartridge goes into this half turned by half a turn
void cartridge_task(void);
void cartridge_look_every(uint16_t ms);     // how often it looks whether there is a cartridge
void cartridge_sleep(void);                 // before the controller is switched off: only the keys stay as they are

bool cartridge_is_turned(void);             // so this half is the rhs
cartridge_state_t cartridge_state(void);
uint8_t cartridge_changes(void);            // another number after every change of the description, or of whether there is one
const description_t *cartridge_description(void);                   // NULL unless it is running
const uint8_t *cartridge_bytes(uint16_t *length);                   // the same as in the chip, and 0 bytes unless it is running

uint8_t cartridge_columns(void);            // a bit for each column that the row which is low now has pressed
uint16_t cartridge_rest(void);              // the ms until cartridge_task has something to do, if its lines stay as they are
uint8_t cartridge_lines(void);              // a bit for each line that changes when there is something to do, keys included

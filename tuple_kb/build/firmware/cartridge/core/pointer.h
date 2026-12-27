// Whatever moves the pointer on a cartridge: its sensor and its analog axes, together.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "description.h"

// How far it has gone in all since the controller started. The numbers go round, so only differences mean something: this way nothing is
// lost when they are looked at less often than they change, and one that has another cartridge goes on where it was.
typedef struct {
    int16_t x, y;                           // counts, to the right and towards the user
    int8_t h, v;                            // steps of the wheel, to the right and away from the user
    uint8_t buttons;                        // that are held now
} pointer_t;

extern pointer_t pointer;

void pointer_start(const description_t *description, bool turned);
void pointer_stop(void);                    // lets go of the buttons
bool pointer_task(void);                    // false: its sensor has stopped answering
void pointer_check(void);                   // now and then: starts a sensor again that has lost its settings
bool pointer_is_starting(void);             // its sensor isn't ready yet
bool pointer_is_silent(void);               // and it has already failed to answer
void pointer_sleep(void);
uint16_t pointer_rest(void);                // the ms until pointer_task has something to do, if its lines stay as they are
uint8_t pointer_lines(void);                // a bit for each line that changes when there is something to do

// Where a stick is when nobody touches it. A hand may still be on it just after it went in, so it only counts once it has been still.
typedef struct {
    int32_t at;
    uint32_t since;
    bool known;
} middle_t;

void middle_forget(middle_t *middle);
int32_t middle_lean(middle_t *middle, int32_t value, int32_t full);     // how far it leans, in counts a look. `full`: the most it can

// For whoever turns movement into scrolling: whole steps out of counts, and what is left over stays in `rest`.
int16_t pointer_steps(int32_t *rest, int32_t counts, int32_t step);

// The same for a ball, which never rolls quite straight: of its two ways, across and along, only the one it mostly goes counts, or both when
// it goes about as far in each.
typedef struct {
    int32_t rest[2], went[2];
} scroll_t;

int16_t pointer_scroll(scroll_t *scroll, bool along, int32_t counts, int32_t step);

// What the pointing module on this half does, if it has one.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "port.h"
#include "sensors.h"

#define STEP_PARTS 4                        // so that scrolling can be slowed down without jumps

// How far it has gone in all since the controller started. The numbers go round, so only differences mean something: this way nothing is
// lost when they are looked at less often than they change.
typedef struct {
    int16_t x, y;                           // counts, to the right and towards the user
    int8_t h, v;                            // the wheel, to the right and away from the user, in parts of a step
    uint8_t buttons;                        // that are held now
    sensor_t sensor;                        // what moves it: NO_SENSOR until one has answered
} pointer_t;

#define FURTHEST 2048                       // counts between two looks: no hand is faster

extern pointer_t pointer;

void pointer_start(sensor_t only, bool on_rhs);     // asks that one, or with NO_SENSOR each in turn, until one answers. Without this nothing
                                            // below does anything
void pointer_task(void);
void pointer_sleep(void);                   // its lines are the caller's to let go of
uint16_t pointer_rest(void);                // the ms until pointer_task has something to do, if its lines stay as they are
bool pointer_has_checks(void);              // whether pointer_task is of use now and then even so, to find a sensor that hangs
uint8_t pointer_lines(bool high);           // a bit for the line that is high, or low, when there is something to do. As pointer_rest left it

// Whole steps out of counts. What is left over stays in `rest`.
int16_t pointer_steps(int32_t *rest, int64_t counts, int32_t step);

int32_t pointer_possible(int32_t movement);     // no more than FURTHEST

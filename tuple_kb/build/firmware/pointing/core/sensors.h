// The sensors that a pointing module can have. Each is a set of functions, so that nothing but its own file knows how it works.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "port.h"
#include "settings.h"

typedef struct {
    int32_t x, y;                           // counts since the last look: to the right, and towards the user
    bool news;                              // false: nothing has happened, and the rest says nothing
    bool scrolls;                           // the movement is that of fingers that scroll
    uint8_t tapped;                         // mouse buttons
} motion_t;

#define START_DONE (-1)
#define START_FAILED (-2)

typedef struct {
    int16_t (*start)(const pointing_t *settings, uint8_t step);     // ms until it wants the next step, or one of the above
    bool (*look)(const pointing_t *settings, motion_t *motion);     // false: it doesn't answer, or has lost its settings
    bool (*works)(const pointing_t *settings);                      // asked now and then: false as above. NULL: it sees to that
    void (*sleep)(bool runs);               // it may not, while it is still being started
    uint8_t event_line;                                         // that changes when there is something to look at
    bool event_level;                                           // of that line then
} sensor_driver_t;

extern const sensor_driver_t pmw3610_driver, iqs5xx_driver;

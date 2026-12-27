// The pointing sensors a cartridge can have. Each is a set of functions, so that nothing but its own file knows how it works.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "description.h"

#define COUNT 100                           // movements are in hundredths of a count, for sticks that lean a little

typedef struct {
    int32_t x, y;                           // since the last look: to the right, and towards the user
    bool news;                              // false: nothing has happened, and the rest says nothing
    bool scrolls;                           // the movement is that of fingers that scroll
    uint8_t held;                           // mouse buttons, while they are held
    uint8_t tapped;                         // and those that were only tapped
} motion_t;

#define START_DONE (-1)
#define START_FAILED (-2)

typedef struct {
    int16_t (*start)(const sensor_t *sensor, uint8_t step);     // the milliseconds until it wants the next step, or one of the above
    bool (*look)(const sensor_t *sensor, motion_t *motion);     // false: it doesn't answer, or has lost its settings
    bool (*works)(void);                                        // asked now and then: false as above
    void (*sleep)(void);
    uint8_t event_line;                                         // LINES: it has none, and is looked at all the time
    bool event_level;                                           // of that line, when there is something to look at
} sensor_driver_t;

extern const sensor_driver_t pmw3610_driver, iqs5xx_driver, registers_driver;

#define LOOK_MS 8

// The movement in one look of a stick that leans so far, of `full`: when it leans all the way, 1000 counts a second.
int32_t lean(int32_t deflection, int32_t full);

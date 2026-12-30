// The sensors that a pointing module can have. Each is a set of functions, so that nothing but its own file knows how it works.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "port.h"

typedef enum { NO_SENSOR, PMW3610, IQS5XX, AS5600, OWN, SENSORS } sensor_t;
#define LAST_ASKED IQS5XX                   // up to there each is asked in turn. A module with one of the others has resistors: bay.h

typedef struct {
    uint8_t turn;                           // quarter turns clockwise, as it is mounted
    uint16_t cpi;                           // counts per inch, for a sensor that can be told
    uint16_t speed;                         // percent, to start with: `tuning.h`
    uint16_t scroll_step;                   // counts of the sensor
    uint32_t scroll_layers, slow_layers;    // a bit for each layer in which moving scrolls, or moves slowly
    uint16_t typing_ms;                     // how long after a key it is left alone, as the hand may only have brushed it
    bool taps;                              // a tap is a click
    bool on_battery;                        // it may rest between movements
} pointing_t;

extern const pointing_t pointing[SENSORS];  // how the module with that sensor behaves, in `modules.c`

typedef struct {
    int32_t x, y;                           // counts since the last look: to the right, and towards the user
    bool news;                              // false: nothing has happened, and the rest says nothing
    bool scrolls;                           // the movement is that of fingers that scroll
    uint8_t tapped, held;                   // mouse buttons: pressed and let go of again, and those that are down
    int16_t h, v;                           // the wheel, for a module that says so itself: as in pointer.h
} motion_t;

#define START_DONE (-1)
#define START_FAILED (-2)

typedef struct {
    int16_t (*start)(const pointing_t *settings, uint8_t step);     // ms until it wants the next step, or one of the above
    bool (*look)(const pointing_t *settings, motion_t *motion);     // false: it doesn't answer, or has lost its settings
    bool (*works)(const pointing_t *settings);                      // asked now and then: false as above. NULL: it sees to that
    void (*sleep)(void);                    // NULL: it does so by itself
    line_t event_line;                                          // that changes when there is something to look at, or NO_LINE
    bool event_level;                                           // of that line then
    bool says_as_seen;                                          // it is the same whichever way round the module goes in
} sensor_driver_t;

extern const sensor_driver_t pmw3610_driver, iqs5xx_driver, as5600_driver, own_driver;

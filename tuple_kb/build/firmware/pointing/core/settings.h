// What a keyboard's pointing modules are, and how they are to behave. `settings.c` has the values: the firmware's generator writes it.
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef enum { SENSOR_PMW3610, SENSOR_IQS5XX, SENSORS } sensor_kind_t;

typedef struct {
    sensor_kind_t sensor;
    uint8_t turn;                           // quarter turns clockwise, as it is mounted
    uint16_t cpi;                           // counts per inch, for a sensor that can be told
    uint16_t speed;                         // percent, to start with: `tuning.h`
    uint16_t scroll_step;                   // counts of the sensor
    uint32_t scroll_layers, slow_layers;    // a bit for each layer in which moving scrolls, or moves slowly
    uint16_t typing_ms;                     // how long after a key it is left alone, as the hand may only have brushed it
    bool taps;                              // a tap is a click
    bool on_battery;                        // its sensor may rest between movements
} pointing_t;

enum { LHS, RHS };

extern const pointing_t *const pointing[2];     // by half. NULL: it has no pointing module

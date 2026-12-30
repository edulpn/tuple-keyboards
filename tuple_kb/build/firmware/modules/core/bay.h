// What is in this half's module bay. The firmware knows every module there is, and finds out when the controller starts which one it has:
// a module without a chip that could say so has a resistor that holds MISO low or high, or one that holds CS low, or both. Without any,
// one of the sensors answers, or the bay is empty. One combination is for whatever has an address on I2C, and that says the rest.
// `modules.c` has the modules: the firmware's generator writes it.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "port.h"
#include "sensors.h"
#include "sliders.h"

typedef enum { STRAP_OPEN, STRAP_LOW, STRAP_HIGH } strap_t;

#define MAX_KEYS 4                          // on one module, a line each: those that are left beside those two
#define TURNS (1 + MAX_SLIDERS)             // what can be turned on one: the knob, then the sliders

typedef struct {
    strap_t miso, cs;
    uint8_t address;                        // on I2C, for one that has the same resistors as others. 0: these say enough
    uint8_t knob;                           // changes of its contacts from one click to the next. 0: it has none
    uint8_t keys, first_key;                // how many, and where they begin among those of all modules
    line_t key_lines[MAX_KEYS];             // none if its own controller has the keys
    bool own_pulls;                         // switches that stay as they are put: resistors hold their lines high, weak enough for a battery
    uint8_t screen;                         // how many dots high it is, 0: none
    uint8_t sliders;                        // how many
    bool dims_leds;                         // it draws a lot
    sensor_t sensor;                        // that moves the pointer, or NO_SENSOR
} module_t;

extern const module_t modules[];
extern const uint8_t module_count;
extern const bool on_battery;

void bay_start(bool on_rhs);                // where a module goes in turned by half a turn
void bay_task(void);
void bay_sleep(void);                       // the supply may go off then: nothing feeds a module through its lines

uint16_t bay_keys(void);                    // a bit for each key of all modules that is pressed
uint16_t bay_switches(void);                // those of them that are switches, which stay on by themselves
int8_t bay_turned(uint8_t which);           // clicks of the knob since this was asked last, clockwise ones above 0. From 1 on steps of a
                                            // slider, from the left as the user sees them, those away from the user above 0
void bay_show(uint8_t layer, bool caps);    // on whatever it has for that. May be called at any time
void bay_light(bool on);                    // off while nobody types
bool bay_dims_leds(void);                   // its module draws so much that the LEDs under the keys have to leave it some, or may do so

// For a firmware that rests in between:
#define FOREVER 0xFFFF
uint16_t bay_rest(void);                    // ms until bay_task has something to do, if its lines stay as they are
uint8_t bay_lines(bool high);               // a bit for each line that says so by being high, or low: contacts by not being as bay_task
                                            // last saw them. After bay_rest
uint8_t bay_wakes(bool high);               // and for each that may wake a sleeping half so
bool bay_has_checks(void);                  // whether bay_task is of use now and then even so, to find a sensor that hangs

// A module's sliders, read by an ADS1115 on I2C. A computer can only be told "louder" and "quieter", so each slider is a knob with two ends:
// it has so many steps, and at an end it goes on until whatever it sets is sure to be at its own end. So the two agree again.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define MAX_SLIDERS 4

void sliders_start(uint8_t count, bool on_battery);
void sliders_task(void);
int8_t sliders_take(uint8_t which);         // steps since this was asked last, those towards the far end above 0
uint16_t sliders_rest(void);
void sliders_sleep(void);

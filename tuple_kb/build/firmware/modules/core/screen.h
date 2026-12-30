// A module's screen, an OLED of 128 dots across with an SSD1306 or an SH1106 on I2C. It shows the layer, and whether caps lock is on.
#pragma once
#include <stdbool.h>
#include <stdint.h>

extern const char *const screen_title, *const screen_layers[];      // in `modules.c`
extern const uint8_t screen_layer_count;

void screen_start(uint8_t height, bool on_rhs);
void screen_show(uint8_t layer, bool caps); // may be called at any time, also without a screen
void screen_light(bool on);                 // off while nobody types: it draws the most of all on a battery, and wears
void screen_task(void);                     // sends a little of what has changed, so that no key waits for it
uint16_t screen_rest(void);
void screen_sleep(void);

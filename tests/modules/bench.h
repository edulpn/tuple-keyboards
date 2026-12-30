// A half's module port with any module on it, as numbers: what the firmware's code sees while the tests run it on the computer. Time
// only passes when the code waits, or when a test lets it.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "port.h"

#define NEVER -1000000000LL

extern long long now;                       // ns, counting the shortest time that every wait can take
extern bool level[LINES], output[LINES], there, loose, mute;     // whether the module is there at all, its cable, and its chip

void stop(const char *why);                 // the code has done what the hardware wouldn't put up with
void at_least(long long since, long long ns, const char *what);

// One of them, by its plugin's name, or "none": module.c
void module_in(const char *name);
void module_presses(line_t line, bool down);        // a key of it that is on this line
void module_turns(int changes);                     // the knob, by so many changes of its contacts, one a millisecond, clockwise above 0
void module_goes_on(void);                          // after each millisecond
void module_says_screen(void);                      // what the screen shows, by the text that it was sent as dots
void module_loses_power(void);
int module_register(int at);
int module_fed(void);                       // the lines that the firmware drives or pulls up
int module_floats(void);                    // and those that it listens to although nothing holds them, which costs a battery something
void module_input(line_t line);
void module_input_high(line_t line);
void module_input_low(line_t line);
void module_release(line_t line);
void module_output(line_t line, bool high);
void module_write(line_t line, bool high);
bool module_reads(line_t line);
bool module_i2c_write(uint8_t address, const uint8_t *data, uint8_t count);
bool module_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count);
void module_waits(uint32_t us);

// The trackball's sensor: ball.c
void ball_in(void);
void ball_moves(int x, int y);
void ball_line(line_t line, bool high);     // the firmware has changed a line
bool ball_reads(line_t line);
void ball_loses_power(void);
int ball_register(int at);

// The screen of a module with one: oled.c
void screen_in(bool is_1106);
bool screen_written(const uint8_t *data, uint8_t count);
bool screen_read(uint8_t *into, uint8_t count);
void screen_loses_power(void);

// The chips that are small: chips.c
typedef enum { NO_CHIP, ADC, DIAL, CONTROLLER } chip_t;
bool chip_has(chip_t chip, uint8_t address);
bool chip_written(chip_t chip, const uint8_t *data, uint8_t count);
bool chip_read(chip_t chip, const uint8_t *from, uint8_t *into, uint8_t count);
int chip_register(int at);
void chips_lose_power(void);
void own_module_restarts(void);
void own_module_moves_half(bool second);
void slider_goes(int which, int per_mille);         // away from the user, on the lhs
void dial_turns(int counts);                        // clockwise, 4096 for a whole turn
bool module_does(const char *what);                 // one of the commands for these: see bench.c

// The trackpad: pad.c
void pad_in(void);
void pad_says(int one_finger, int two_fingers, int fingers, int x, int y);
void pad_line(line_t line, bool high);
bool pad_reads(line_t line);
bool pad_written(const uint8_t *data, uint8_t count);
bool pad_read(const uint8_t *from, uint8_t *into, uint8_t count);
void pad_loses_power(void);
int pad_register(int at);

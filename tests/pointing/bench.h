// A half's module port with a pointing module on it, as numbers: what the firmware's code sees while the tests run it on the computer. Time
// only passes when the code waits, or when a test lets it.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "port.h"
#include "settings.h"

#define NEVER -1000000000LL

extern long long now;                       // ns, counting the shortest time that every wait can take
extern bool level[LINES], output[LINES], there, loose;     // whether the module is there at all, and its cable

void stop(const char *why);                 // the code has done what the hardware wouldn't put up with
void at_least(long long since, long long ns, const char *what);

// Whichever of the two these settings are for: module.c
void module_in(const pointing_t *settings);
void module_loses_power(void);
int module_register(int at);
int module_fed(void);                       // the lines that the firmware drives or pulls up
void module_input(line_t line);
void module_input_high(line_t line);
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

// The trackpad: pad.c
void pad_in(void);
void pad_says(int one_finger, int two_fingers, int fingers, int x, int y);
void pad_line(line_t line, bool high);
bool pad_reads(line_t line);
bool pad_written(const uint8_t *data, uint8_t count);
bool pad_read(const uint8_t *from, uint8_t *into, uint8_t count);
void pad_loses_power(void);
int pad_register(int at);

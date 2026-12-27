// A half's module port with a cartridge in it, as numbers: what the firmware's code for cartridges sees while the tests run it on the
// computer. Time only passes when the code waits, or when a test lets it.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "port.h"

#define NEVER -1000000000LL

extern long long now;                       // ns, counting the shortest time that every wait can take
extern bool level[LINES], output[LINES];
extern bool pulled[LINES];                  // held high by the controller

void stop(const char *why);                 // the code has done what the hardware wouldn't put up with
void at_least(long long since, long long ns, const char *what);

// The trackball's sensor: ball.c
void ball_in(void);
void ball_moves(int x, int y);
void ball_lifts(void);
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

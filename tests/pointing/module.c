// The module port of a half as a controller finds it, with a simulated ball or trackpad on it: see bench.h.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bench.h"

long long now;
bool level[LINES], output[LINES];
bool there = true, loose;
static bool is_ball;
static bool pulled_up[LINES];

void stop(const char *why) {
    printf("stopped: %s at %lld us\n", why, now / 1000);
    exit(1);
}

void at_least(long long since, long long ns, const char *what) {
    if (now - since < ns) stop(what);
}

static void change(line_t line, bool high) {
    if (level[line] == high) return;
    level[line] = high;
    if (is_ball) ball_line(line, high);
    else pad_line(line, high);
}

void module_input(line_t line) {
    output[line] = pulled_up[line] = false;
}

void module_input_high(line_t line) {
    output[line] = false;
    pulled_up[line] = true;
    change(line, true);
}

void module_output(line_t line, bool high) {
    output[line] = true;
    pulled_up[line] = false;
    change(line, high);
}

void module_write(line_t line, bool high) {
    if (!output[line]) stop("a line that isn't an output yet");
    change(line, high);
}

bool module_reads(line_t line) {
    if (loose) return line != LINE_GPIO1;           // it says that there is news, and what it says is all ones
    return !there || (is_ball ? ball_reads(line) : pad_reads(line));
}

static bool bus(uint8_t address, int bytes) {
    now += there ? bytes * 22500LL : 2000000;       // the longest that a firmware waits for it
    return there && address == 0x74 && !is_ball;
}

bool module_i2c_write(uint8_t address, const uint8_t *data, uint8_t count) {
    return bus(address, count) && pad_written(data, count);
}

bool module_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count) {
    return bus(address, from_count + count) && pad_read(from, into, count);
}

void module_waits(uint32_t us) {
    now += us ? (us - 1) * 1000LL : 0;
}

void module_in(const pointing_t *settings) {
    memset(level, true, sizeof(level));
    is_ball = settings && settings->sensor == SENSOR_PMW3610;
    if (is_ball) ball_in();
    else pad_in();
}

void module_loses_power(void) {
    if (is_ball) ball_loses_power();
    else pad_loses_power();
}

int module_register(int at) {
    return is_ball ? ball_register(at) : pad_register(at);
}

int module_fed(void) {
    int lines = 0;
    for (int line = 0; line < LINES; line++) lines += output[line] || pulled_up[line];
    return lines;
}

// Runs pointing/core as a half does that has the module: bench lhs|rhs. The commands of a test, one per line on stdin:
//   run MS             lets time pass         unplug, plug     the module isn't there, and is
//   move X Y           the ball               pad ONE TWO FINGERS X Y     what the trackpad reports
//   power              it fails for a moment  sleep            the keyboard goes to sleep
// And what it asks: pointer, get AT (a register of the sensor), rest (the ms until the code wants to run again).
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bench.h"
#include "pointer.h"

long long now;
bool level[LINES], output[LINES];
static bool is_ball, there = true;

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

void port_input(line_t line) {
    output[line] = false;
}

void port_input_high(line_t line) {
    output[line] = false;
    change(line, true);
}

void port_output(line_t line, bool high) {
    output[line] = true;
    change(line, high);
}

void port_write(line_t line, bool high) {
    if (!output[line]) stop("a line that isn't an output yet");
    change(line, high);
}

bool port_read(line_t line) {
    return !there || (is_ball ? ball_reads(line) : pad_reads(line));
}

static bool bus(uint8_t address, int bytes) {
    now += there ? bytes * 22500LL : 2000000;       // the longest that a firmware waits for it
    return there && address == 0x74 && !is_ball;
}

bool port_i2c_write(uint8_t address, const uint8_t *data, uint8_t count) {
    return bus(address, count) && pad_written(data, count);
}

bool port_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count) {
    return bus(address, from_count + count) && pad_read(from, into, count);
}

void port_wait_us(uint16_t us) {
    now += us ? (us - 1) * 1000LL : 0;
}

uint32_t port_now(void) {
    return now / 1000000;
}

static void run(int ms) {
    for (long long end = now + ms * 1000000LL; now < end; now += 1000000) pointer_task();
}

static void act(const char *what) {
    int a, b, c, x, y;
    if (!strcmp(what, "run") && scanf("%d", &a)) run(a);
    else if (!strcmp(what, "move") && scanf("%d %d", &a, &b) == 2) ball_moves(a, b);
    else if (!strcmp(what, "pad") && scanf("%d %d %d %d %d", &a, &b, &c, &x, &y) == 5) pad_says(a, b, c, x, y);
    else if (!strcmp(what, "power")) is_ball ? ball_loses_power() : pad_loses_power();
    else if (!strcmp(what, "plug") || !strcmp(what, "unplug")) there = what[0] == 'p';
    else if (!strcmp(what, "sleep")) pointer_sleep();
    else if (!strcmp(what, "pointer")) printf("%d %d %d %d %d\n", pointer.x, pointer.y, pointer.h, pointer.v, pointer.buttons);
    else if (!strcmp(what, "get") && scanf("%i", &a)) printf("%d\n", is_ball ? ball_register(a) : pad_register(a));
    else if (!strcmp(what, "driven")) {
        int lines = 0;
        for (int line = 0; line < LINES; line++) lines += output[line];
        printf("%d\n", lines);
    }
    else if (!strcmp(what, "rest")) printf("%d\n", pointer_rest());
    else stop(what);
}

int main(int count, char **arguments) {
    char what[16];
    const pointing_t *settings = pointing[count > 1 && !strcmp(arguments[1], "rhs") ? RHS : LHS];
    memset(level, true, sizeof(level));
    is_ball = settings && settings->sensor == SENSOR_PMW3610;
    if (is_ball) ball_in();
    else pad_in();
    pointer_start(settings);
    while (scanf("%15s", what) == 1) act(what);
    return 0;
}

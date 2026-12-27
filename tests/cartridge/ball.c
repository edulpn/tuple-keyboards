// A PMW3610 as its datasheet describes it, on lines that are only numbers. It stops the test with a message when the driver does something
// that the sensor wouldn't put up with.
#include <stdlib.h>
#include <string.h>
#include "bench.h"

#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))

static uint8_t registers[256];
static int ball_x, ball_y;                        // moved since the sensor was last read
static int bits, shifted, address, page, burst;   // of the transfer that is going on
static bool sending, bit_out, asleep, open_line;
static long long clock_edge = NEVER, selected = NEVER, byte_end = NEVER, unlocked = NEVER, reset_low = NEVER, awake = NEVER, written = NEVER;
static long long tested = NEVER;                  // since when it tests itself

static int clamped(int value) {
    return MIN(MAX(value, -2048), 2047);
}

static uint8_t read_register(int at) {
    static uint8_t latched[4];
    if (at == 0x02 || (at == 0x12 && burst == 0)) {
        int x = clamped(ball_x), y = clamped(ball_y);
        latched[0] = x || y ? 0x80 : 0;
        latched[1] = x & 0xFF;
        latched[2] = y & 0xFF;
        latched[3] = (x >> 4 & 0xF0) | (y >> 8 & 0x0F);
        ball_x -= x;
        ball_y -= y;
    }
    if (at >= 0x02 && at <= 0x05) return latched[at - 0x02];
    if (at == 0x12) return burst < 4 ? latched[burst++] : 0;
    if (at == 0x2D && now - tested < 40000000) return 0;
    return registers[page + at];
}

static void write_register(int at, uint8_t value) {
    if (at == 0x41) {
        unlocked = value == 0xBA ? now : NEVER;
        return;
    }
    if (unlocked == NEVER) stop("a setting without the clock for it");
    at_least(unlocked, 300000, "a setting before its clock runs");
    if (at == 0x7F) page = value == 0xFF ? 0x80 : 0;
    else registers[page + at] = at == 0x2D ? 0x0F : value;
    if (at == 0x2D) tested = now;
    if (at == 0x3B) asleep = value == 0xE7;
}

static bool data(void) {                                // MOSI reaches it through a resistor, so the sensor wins
    return sending ? bit_out : output[LINE_MOSI] ? level[LINE_MOSI] : true;
}

static void clocked(bool high) {
    at_least(clock_edge, 1000, "half a clock is too short");
    clock_edge = now;
    if (level[LINE_CS]) return;
    if (!high) {
        if (bits == 8 && !(address & 0x80)) {
            at_least(byte_end, 4000, "reading before the sensor has the answer");
            sending = true;
        }
        if (sending) {
            if (output[LINE_MOSI]) stop("both ends drive the line");
            if (bits % 8 == 0) shifted = read_register(address);
            bit_out = shifted >> (7 - bits % 8) & 1;
        }
        return;
    }
    if (bits == 0) at_least(selected, 120, "a clock too soon after the chip select");
    if (!sending) shifted = (shifted << 1 | data()) & 0xFF;
    bits++;
    if (bits == 8) {
        address  = shifted;
        byte_end = now;
    } else if (bits == 16 && address & 0x80) {
        write_register(address & 0x7F, shifted);
        written = now;
    }
}

static void select_chip(bool high) {
    if (high) {
        if (address & 0x80) at_least(clock_edge, 10000, "the chip select ends a write too soon");
        sending = false;
    } else {
        at_least(awake, 150000000, "talking to a sensor that is still starting");
        at_least(written, 30000, "too soon after a write");
        bits = burst = address = 0;
        selected = now;
        if (!level[LINE_SCLK]) stop("the clock has to rest high");
    }
}

static void reset(void) {
    memset(registers, 0, sizeof(registers));
    registers[0x00] = 0x3E;
    registers[0x85] = 6;
    page            = 0;
    unlocked        = NEVER;
    awake           = now;
    asleep          = false;
}

void ball_in(void) {
    reset();
    awake = NEVER;                                      // it has had power for long enough, unlike after a reset
    ball_x = ball_y = 0;
    open_line = false;
}

void ball_loses_power(void) {                           // and has had it back for a while
    reset();
    awake = NEVER;
}

void ball_moves(int x, int y) {
    ball_x += x;
    ball_y += y;
}

void ball_lifts(void) {                                  // MISO's contact is the first to open
    open_line = true;
    ball_x = ball_y = 1;
}

int ball_register(int at) {
    return registers[at];
}

void ball_line(line_t line, bool high) {
    if (line == LINE_SCLK) clocked(high);
    if (line == LINE_CS) select_chip(high);
    if (line != LINE_GPIO2) return;
    if (!high) reset_low = now;
    else at_least(reset_low, 1000000, "the reset is too short");
    if (high) reset();
}

bool ball_reads(line_t line) {
    if (line == LINE_GPIO1) return asleep || !(ball_x || ball_y);
    if (line == LINE_MISO && open_line) return pulled[line] || rand() & 1;
    return line == LINE_MISO ? data() : level[line];
}

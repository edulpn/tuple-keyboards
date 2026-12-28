// An IQS5xx trackpad, as far as the driver uses it: registers behind two address bytes, and RDY, which is high while it listens.
#include <string.h>
#include "bench.h"

static uint8_t registers[0x700];
static bool talking, reset_low;
static long long low_since, ready_at = NEVER;

static bool configured(void) {
    return registers[0x58E] & 0x40;
}

static void restart(void) {
    memset(registers, 0, sizeof(registers));
    registers[0x0F] = 0x80;                 // it says that it was reset, until somebody has seen it
    talking = true;                         // it wants to be set up
    ready_at = now + 20000000;
}

void pad_in(void) {
    restart();
}

void pad_loses_power(void) {
    restart();
    ready_at = now;
}

void pad_says(int one_finger, int two_fingers, int fingers, int x, int y) {
    const uint8_t data[] = {one_finger, two_fingers, registers[0x0F], 0, fingers, x >> 8, x, y >> 8, y};
    if (!configured()) stop("the trackpad isn't set up");
    bool gesture = one_finger || two_fingers, moves = x || y, touches = fingers != registers[0x11];
    memcpy(registers + 0x0D, data, sizeof(data));
    int events = registers[0x58F];          // it only speaks up for what it was asked to
    talking |= !(events & 0x01) || (gesture && events & 0x02) || (moves && events & 0x04) || (touches && events & 0x40);
}

void pad_line(line_t line, bool high) {
    if (line == LINE_GPIO1 && output[line]) stop("both ends drive the line");
    if (line != LINE_GPIO2) return;
    if (!high) low_since = now;
    else at_least(low_since, 100000, "the reset is too short");
    if (high && reset_low) restart();
    reset_low = !high;
}

bool pad_reads(line_t line) {               // without event mode it speaks up all the time
    if (line == LINE_GPIO1) return now >= ready_at && (talking || !(registers[0x58F] & 1));
    return level[line];
}

static bool listens(const uint8_t *address) {
    if (reset_low) return false;
    if (!pad_reads(LINE_GPIO1)) stop("talking to the trackpad while it doesn't listen");
    return (address[0] << 8 | address[1]) < (int)sizeof(registers);
}

bool pad_written(const uint8_t *data, uint8_t count) {
    int at = data[0] << 8 | data[1];
    if (at == 0xEEEE) {
        talking = false;
        return true;
    }
    if (!listens(data)) return false;
    if (at == 0x431 && data[2] & 0x80) registers[0x0F] = 0;
    memcpy(registers + at, data + 2, count - 2);
    return true;
}

bool pad_read(const uint8_t *from, uint8_t *into, uint8_t count) {
    if (!listens(from)) return false;
    memcpy(into, registers + (from[0] << 8 | from[1]), count);
    return true;
}

int pad_register(int at) {
    return registers[at];
}

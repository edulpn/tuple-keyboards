// Any I2C sensor that is read from fixed registers: written to at the start, then read again and again. The description says what.
#include <stdlib.h>
#include <string.h>
#include "sensors.h"

enum { TWO_BYTE_ADDRESS = 1, TWO_BYTE_VALUE = 2, BIG_ENDIAN_VALUE = 4, LEANS = 8, UNSIGNED = 16 };
enum { AT_ADDRESS, AT_FLAGS, AT_FROM, AT_COUNT = 4, AT_X, AT_Y, AT_FULL, AT_START_COUNT = 9, AT_WRITES };
#define MOST_READ 16

static int32_t middle_x, middle_y;
static bool middle_known;

// The writes follow each other: how many bytes, and those. No bytes: a wait, of as many milliseconds as the next byte says.
static const uint8_t *write_at(const sensor_t *sensor, uint8_t index) {
    const uint8_t *write = sensor->registers + AT_WRITES, *end = sensor->registers + sensor->registers_length;
    while (index-- && write < end) write += 1 + (*write ? *write : 1);
    return write < end && write + 1 + (*write ? *write : 1) <= end ? write : NULL;
}

static bool sends(const sensor_t *sensor, const uint8_t *write) {
    return !*write || port_i2c_write(sensor->registers[AT_ADDRESS], write + 1, *write);
}

static int16_t start(const sensor_t *sensor, uint8_t step) {
    middle_known = false;
    if (sensor->registers_length < AT_WRITES || sensor->registers[AT_COUNT] > MOST_READ) return START_FAILED;
    if (step == sensor->registers[AT_START_COUNT]) return START_DONE;
    const uint8_t *write = write_at(sensor, step);
    if (!write || !sends(sensor, write)) return START_FAILED;
    return *write ? 1 : write[1];
}

static int32_t value(const uint8_t *data, uint8_t flags) {
    if (!(flags & TWO_BYTE_VALUE)) return flags & UNSIGNED ? data[0] : (int8_t)data[0];
    uint16_t both = flags & BIG_ENDIAN_VALUE ? data[0] << 8 | data[1] : data[0] | data[1] << 8;
    return flags & UNSIGNED ? both : (int16_t)both;
}

static bool finish(const sensor_t *sensor) {                // the writes after those of the start belong to every look
    const uint8_t *write;
    for (uint8_t i = sensor->registers[AT_START_COUNT]; (write = write_at(sensor, i)); i++)
        if (!sends(sensor, write)) return false;
    return true;
}

static void leaning(const uint8_t *record, int32_t x, int32_t y, motion_t *motion) {
    int32_t full = record[AT_FULL] | record[AT_FULL + 1] << 8;
    if (!middle_known) {                                    // nobody touches it just after it went in
        middle_x = x;
        middle_y = y;
        middle_known = true;
    }
    motion->x = lean(x - middle_x, full);
    motion->y = lean(y - middle_y, full);
}

static bool look(const sensor_t *sensor, motion_t *motion) {
    const uint8_t *record = sensor->registers, flags = record[AT_FLAGS], size = flags & TWO_BYTE_VALUE ? 2 : 1;
    const uint8_t *from = record + AT_FROM + (flags & TWO_BYTE_ADDRESS ? 0 : 1);
    uint8_t data[MOST_READ];
    if (record[AT_X] + size > record[AT_COUNT] || record[AT_Y] + size > record[AT_COUNT]) return false;
    if (!port_i2c_read(record[AT_ADDRESS], from, flags & TWO_BYTE_ADDRESS ? 2 : 1, data, record[AT_COUNT])) return false;
    motion->news = true;
    int32_t x = value(data + record[AT_X], flags), y = value(data + record[AT_Y], flags);
    if (flags & LEANS) {
        leaning(record, x, y, motion);
    } else {
        motion->x = x * COUNT;
        motion->y = y * COUNT;
    }
    return finish(sensor);
}

static bool works(void) {
    return true;                                            // one that doesn't answer is found when it is looked at
}

static void go_to_sleep(void) {}

const sensor_driver_t registers_driver = {start, look, works, go_to_sleep, LINES, false};

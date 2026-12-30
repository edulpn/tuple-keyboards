// ams AS5600, which sees which way a magnet above it is turned: the module's scroll dial.
#include "sensors.h"
#include <stddef.h>

#define ADDRESS 0x36
#define SETTINGS 0x07
#define ANGLE 0x0E
#define ROUND 4096                          // counts

#define STEADY 0x08                         // it moves by 2 counts at least
#define SAVES 0x01                          // looks every 5 ms and not all the time
#define SAVES_MORE 0x20                     // and every 100 ms once it has been still for a minute

static int16_t last;

static uint8_t steady(const pointing_t *settings) {
    return settings->on_battery ? STEADY | SAVES : STEADY;
}

static uint8_t sleepy(const pointing_t *settings) {
    return settings->on_battery ? SAVES_MORE : 0;
}

static bool read(uint8_t at, uint8_t into[2]) {
    return port_i2c_read(ADDRESS, &at, 1, into, 2);
}

static bool find_angle(int16_t *angle) {
    uint8_t bytes[2];
    if (!read(ANGLE, bytes)) return false;
    *angle = (bytes[0] & 0x0F) << 8 | bytes[1];
    return true;
}

static int16_t start(const pointing_t *settings, uint8_t step) {
    (void)step;
    const uint8_t message[] = {SETTINGS, sleepy(settings), steady(settings)};
    return port_i2c_write(ADDRESS, message, sizeof(message)) && find_angle(&last) ? START_DONE : START_FAILED;
}

static bool look(const pointing_t *settings, motion_t *motion) {
    (void)settings;
    int16_t angle;
    if (!find_angle(&angle)) return false;
    int16_t turned = (angle - last + ROUND + ROUND / 2) % ROUND - ROUND / 2;
    last = angle;
    motion->news = motion->scrolls = turned;
    motion->y = turned;
    return true;
}

static bool works(const pointing_t *settings) {
    uint8_t now[2];
    return read(SETTINGS, now) && now[0] == sleepy(settings) && now[1] == steady(settings);
}

const sensor_driver_t as5600_driver = {.start = start, .look = look, .works = works, .event_line = NO_LINE, .says_as_seen = true};

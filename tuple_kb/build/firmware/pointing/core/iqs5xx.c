// Azoteq IQS5xx, the trackpads' controller. It holds RDY high while it has something to say, and then waits to be read.
#include "sensors.h"

#define ADDRESS 0x74
#define READY LINE_GPIO1
#define RESET LINE_GPIO2
#define FIRST_WAIT 2                        // the step that waits for RDY for the first time
#define LONGEST_WAIT 100                    // steps of 2 ms

static bool write(uint16_t at, uint8_t value) {
    const uint8_t message[] = {at >> 8, at, value};
    return port_i2c_write(ADDRESS, message, sizeof(message));
}

static bool write_two(uint16_t at, uint16_t value) {
    const uint8_t message[] = {at >> 8, at, value >> 8, value};
    return port_i2c_write(ADDRESS, message, sizeof(message));
}

static bool end_of_talk(void) {
    return write(0xEEEE, 1);
}

static bool set_up(bool taps) {
    bool good = write(0x0431, 0x80);                        // I have seen that you were reset
    good &= write_two(0x057A, 10) && write_two(0x057C, 10); // a look every 10 ms while touched
    good &= write(0x058F, 0x47);                            // speak up for movement, gestures and touch only
    good &= write(0x0669, 0x08);                            // take no notice of a palm
    good &= write(0x06B7, taps);                            // one finger: tap. Pressing and holding would drag while one aims
    good &= write(0x06B8, 0x02 | taps);                     // two fingers: tap, scroll
    good &= write(0x058E, 0x64);                            // the settings are complete: watchdog on, calibrate by itself
    return good & end_of_talk();
}

static int16_t start(const pointing_t *settings, uint8_t step) {
    if (step == 0) {
        port_input(READY);
        port_output(RESET, false);
        return 1;
    }
    if (step == 1) {
        port_input_high(RESET);
        return 10;
    }
    if (!port_read(READY)) return step - FIRST_WAIT < LONGEST_WAIT ? 2 : START_FAILED;
    return set_up(settings->taps) ? START_DONE : START_FAILED;
}

static int16_t signed_number(const uint8_t *bytes) {
    return bytes[0] << 8 | bytes[1];
}

static bool look(const pointing_t *settings, motion_t *motion) {
    (void)settings;
    if (!port_read(READY)) return true;
    const uint8_t from[] = {0x00, 0x0D};
    uint8_t data[9];                        // gestures of one finger, of two, two bytes about itself, fingers, x, y
    if (!port_i2c_read(ADDRESS, from, sizeof(from), data, sizeof(data)) || !end_of_talk()) return false;
    bool was_reset = data[2] & 0x80;
    motion->news = true;
    motion->tapped = data[0] & 0x01 ? 1 : data[1] & 0x01 ? 2 : 0;
    motion->scrolls = data[1] & 0x02;
    if (motion->scrolls || data[4] == 1) {
        motion->x = signed_number(data + 5);
        motion->y = signed_number(data + 7);
    }
    return !was_reset;
}

static bool works(const pointing_t *settings) {
    (void)settings;
    return true;                            // it says so itself after a reset
}

// Its supply goes off then, so nothing may feed it through its reset. Until then it saves power by itself while nothing touches it.
static void go_to_sleep(bool runs) {
    (void)runs;
    port_input(RESET);
}

const sensor_driver_t iqs5xx_driver = {start, look, works, go_to_sleep, READY, true};

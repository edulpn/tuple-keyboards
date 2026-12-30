// PixArt PMW3610, a trackball's sensor. It sends and receives on one line. It is on MISO, and MOSI reaches it through a resistor, which
// takes a slower clock than the controllers' SPI can make on both firmwares. So the pins are moved from here.
#include "sensors.h"

#define CHIP_SELECT LINE_CS
#define CLOCK LINE_SCLK
#define DATA_OUT LINE_MOSI
#define DATA_IN LINE_MISO
#define MOTION LINE_GPIO1
#define RESET LINE_GPIO2

#define HALF_CLOCK 2                        // us
#define STARTS_MS 200                       // after the reset, and for its test of itself. Others' firmware found less to be too short
#define TESTS_MS 50
#define PERFORMANCE 0x11
#define LOOKS 0x0D                          // every 4 ms, and less often once the ball has been still for a while
#define NEVER_RESTS 0xF0                    // or always
#define RUNS_FOR 250                        // times 32 ms: aiming is many small movements, and each should find the sensor awake
// Then it rests, deeper and deeper: how often it looks, times 10 ms, and for how long. So the first movement is 0.1 s late at most
#define REST_1 2                            // every 20 ms
#define REST_1_FOR 255                      // times 16 looks: 82 s
#define REST_2 4                            // every 40 ms
#define REST_2_FOR 117                      // times 128 looks: 10 minutes
#define REST_3 10                           // every 100 ms

static void send(uint8_t byte) {
    for (uint8_t bit = 0x80; bit; bit >>= 1) {
        port_write(CLOCK, false);
        port_write(DATA_OUT, byte & bit);
        port_wait_us(HALF_CLOCK);
        port_write(CLOCK, true);
        port_wait_us(HALF_CLOCK);
    }
}

static void write(uint8_t address, uint8_t value) {
    port_write(CHIP_SELECT, false);
    port_wait_us(2);
    send(address | 0x80);
    send(value);
    port_wait_us(12);
    port_write(CHIP_SELECT, true);
    port_wait_us(32);
}

static uint8_t receive(void) {
    uint8_t byte = 0;
    for (uint8_t i = 0; i < 8; i++) {
        port_write(CLOCK, false);
        port_wait_us(HALF_CLOCK);
        byte = byte << 1 | port_read(DATA_IN);
        port_write(CLOCK, true);
        port_wait_us(HALF_CLOCK);
    }
    return byte;
}

static void read(uint8_t address, uint8_t *into, uint8_t count) {
    port_write(CHIP_SELECT, false);
    port_wait_us(2);
    send(address);
    port_input(DATA_OUT);
    port_wait_us(6);
    while (count--) *into++ = receive();
    port_write(CHIP_SELECT, true);
    port_wait_us(2);
    port_output(DATA_OUT, true);
}

// The sensor only takes settings while its bus has a clock of its own, which it otherwise saves.
static void take_settings(bool open) {
    write(0x41, open ? 0xBA : 0xB5);
    port_wait_us(300);
}

static void set_cpi(uint16_t cpi) {
    uint8_t steps = cpi / 200;
    write(0x7F, 0xFF);
    write(0x05, steps < 1 ? 1 : steps > 16 ? 16 : steps);
    write(0x7F, 0x00);
}

static void hold_in_reset(void) {
    port_output(CHIP_SELECT, true);
    port_output(CLOCK, true);
    port_output(DATA_OUT, true);
    port_input_high(DATA_IN);               // a line that is open says nothing but ones
    port_input_high(MOTION);
    port_output(RESET, false);
}

static bool is_there(void) {
    uint8_t product;
    read(0x00, &product, 1);
    return product == 0x3E;
}

static bool test_itself(void) {
    if (!is_there()) return false;
    take_settings(true);
    write(0x2D, 0x00);
    return true;
}

static uint8_t performance(const pointing_t *settings) {
    return settings->on_battery ? LOOKS : LOOKS | NEVER_RESTS;
}

static bool set_up(const pointing_t *settings) {
    uint8_t result, unused;
    read(0x2D, &result, 1);
    for (uint8_t address = 0x02; address <= 0x05; address++) read(address, &unused, 1);
    write(PERFORMANCE, performance(settings));
    write(0x1B, RUNS_FOR);
    write(0x1C, REST_1);
    write(0x1D, REST_1_FOR);
    write(0x1E, REST_2);
    write(0x1F, REST_2_FOR);
    write(0x20, REST_3);
    set_cpi(settings->cpi);
    take_settings(false);
    return (result & 0x0F) == 0x0F;
}

static int16_t start(const pointing_t *settings, uint8_t step) {
    switch (step) {
        case 0: hold_in_reset(); return 10;
        case 1: port_input_high(RESET); return 1;
        case 2:                             // a contact to ground, if this is another module whose resistors have a bad joint
            if (!port_read(RESET)) return START_FAILED;
            port_output(RESET, true);
            return STARTS_MS;
        case 3: return test_itself() ? TESTS_MS : START_FAILED;
        default: return set_up(settings) ? START_DONE : START_FAILED;
    }
}

static bool look(const pointing_t *settings, motion_t *motion) {
    (void)settings;
    if (port_read(MOTION)) return true;
    uint8_t moved[4];
    read(0x12, moved, sizeof(moved));
    if (!is_there()) return false;          // a line that is open or stuck would look like movement
    if (moved[0] & 0x80) {                  // two numbers of 12 bits, their upper four together in the last byte
        motion->news = true;
        motion->x = (int16_t)((moved[3] & 0xF0) << 8 | moved[1] << 4) >> 4;
        motion->y = (int16_t)((moved[3] & 0x0F) << 12 | moved[2] << 4) >> 4;
    }
    return true;
}

static bool works(const pointing_t *settings) {
    uint8_t setting;
    read(PERFORMANCE, &setting, 1);
    return setting == performance(settings);
}

static void go_to_sleep(void) {             // until the reset at the next start
    take_settings(true);
    write(0x3B, 0xE7);
}

const sensor_driver_t pmw3610_driver = {.start = start, .look = look, .works = works, .sleep = go_to_sleep, .event_line = MOTION, .event_level = false};

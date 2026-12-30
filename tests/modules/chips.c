// The smaller chips that a module can have, as far as their drivers use them: an ADS1115 with sliders, an AS5600 with its magnet, and a
// controller of the module's own, which runs the code that such a module gets.
#include <stdio.h>
#include <string.h>
#include "bench.h"
#include "tuple_module.h"

// ---- ADS1115, SBAS444E table 8-3
#define FULL_VOLTS 26400                    // 3.3 V in its counts, at 4.096 V for all of them

static int slid_to[4];                      // the wiper's counts
static int16_t result;
static uint8_t config[2];
static long long done_at;

void slider_goes(int which, int per_mille) { slid_to[which] = FULL_VOLTS * per_mille / 1000; }

static bool adc_written(const uint8_t *data, uint8_t count) {
    if (data[0] != 1 || count != 3) stop("not the ADC's settings");
    if (now < done_at) stop("the ADC is still at it");
    memcpy(config, data + 1, 2);
    if ((config[0] & 0xCF) != 0xC3 || (config[1] & 0xE3) != 0xE3) stop("not one look at one slider, up to 4.096 V");
    result = slid_to[config[0] >> 4 & 3];
    done_at = now + 1300000;                // 860 a second, 10 % slower, and it has to wake up
    return true;
}

static bool adc_read(const uint8_t *from, uint8_t *into, uint8_t count) {
    const uint8_t zero[] = {result >> 8, result};
    if (from[0] == 0 && now < done_at) stop("the ADC hasn't finished");
    memcpy(into, from[0] == 0 ? zero : config, count);
    return true;
}

// ---- AS5600
static uint8_t dial[0x20];

void dial_turns(int counts) {
    int angle = ((dial[0x0E] << 8 | dial[0x0F]) + counts) & 0xFFF;
    dial[0x0E] = angle >> 8, dial[0x0F] = angle;
}

static bool dial_written(const uint8_t *data, uint8_t count) {
    if (data[0] != 7 || count != 3) stop("the dial's settings are elsewhere");
    memcpy(dial + 7, data + 1, 2);
    return true;
}

static bool dial_read(const uint8_t *from, uint8_t *into, uint8_t count) {
    memcpy(into, dial + from[0], count);
    return true;
}

// ---- the module's own controller
static bool own_written(const uint8_t *data, uint8_t count) {
    tuple_told(data, count);
    return true;
}

static bool own_read(const uint8_t *from, uint8_t *into, uint8_t count) {
    if (from[0]) stop("not from its first byte");
    tuple_begins();
    while (count--) *into++ = tuple_next();
    return true;
}

static const struct {
    uint8_t address;
    bool (*written)(const uint8_t *data, uint8_t count);
    bool (*read)(const uint8_t *from, uint8_t *into, uint8_t count);
} chips[] = {[NO_CHIP] = {0}, [ADC] = {0x48, adc_written, adc_read}, [DIAL] = {0x36, dial_written, dial_read},
             [CONTROLLER] = {OWN_ADDRESS, own_written, own_read}};

bool chip_has(chip_t chip, uint8_t address) { return chip && chips[chip].address == address; }
bool chip_written(chip_t chip, const uint8_t *data, uint8_t count) { return chips[chip].written(data, count); }
bool chip_read(chip_t chip, const uint8_t *from, uint8_t *into, uint8_t count) { return chips[chip].read(from, into, count); }
int chip_register(int at) { return dial[at]; }

void chips_lose_power(void) {
    memset(dial + 7, 0, 2);
    own_module_restarts();
    done_at = 0;
}

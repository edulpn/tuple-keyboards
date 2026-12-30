// See tuning.h.
#include "tuning.h"

#define MOST 6                              // steps of speed, up and down
#define MOST_ANGLE 12

static const uint16_t percent[2 * MOST + 1] = {25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 320, 400};

tuning_t tuning[2][SENSORS];

static int8_t within(int8_t steps, int8_t most) {
    return steps > most ? most : steps < -most ? -most : steps;
}

uint16_t tuning_percent(int8_t steps) {
    return percent[MOST + steps];
}

void tuning_change(tuning_t *of, tune_t what) {
    switch (what) {
    case SLOWER: of->speed--; break;
    case FASTER: of->speed++; break;
    case SCROLL_SLOWER: of->scroll--; break;
    case SCROLL_FASTER: of->scroll++; break;
    case TURN_LEFT: of->angle--; break;
    case TURN_RIGHT: of->angle++; break;
    case FLIP_SCROLL: of->flipped = !of->flipped; break;
    case IGNORE_TYPING: of->eager = !of->eager; break;
    case RESET_TUNING: *of = (tuning_t){0}; break;
    case TUNES: break;
    }
    of->speed = within(of->speed, MOST);
    of->scroll = within(of->scroll, MOST);
    of->angle = within(of->angle, MOST_ANGLE);
}

static uint16_t pack(tuning_t one) {
    return (one.speed & 0x0F) | (one.scroll & 0x0F) << 4 | (one.angle & 0x1F) << 8 | one.flipped << 13 | one.eager << 14;
}

static int8_t with_sign(uint16_t bits, uint8_t count) {
    int8_t value = bits & ((1 << count) - 1);
    return value >> (count - 1) ? value - (1 << count) : value;
}

static tuning_t unpack(uint16_t bits) {
    return (tuning_t){
        .speed = within(with_sign(bits, 4), MOST),
        .scroll = within(with_sign(bits >> 4, 4), MOST),
        .angle = within(with_sign(bits >> 8, 5), MOST_ANGLE),
        .flipped = bits >> 13 & 1,
        .eager = bits >> 14 & 1,
    };
}

static tuning_t *nth(uint8_t i) {
    return &tuning[i / (SENSORS - 1)][i % (SENSORS - 1) + 1];
}

void tuning_pack(uint16_t into[TUNING_SIZE]) {
    for (uint8_t i = 0; i < TUNING_SIZE; i++) into[i] = pack(*nth(i));
}

void tuning_unpack(const uint16_t packed[TUNING_SIZE]) {
    for (uint8_t i = 0; i < TUNING_SIZE; i++) *nth(i) = unpack(packed[i]);
}

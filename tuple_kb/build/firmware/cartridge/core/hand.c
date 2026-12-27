// See hand.h.
#include "hand.h"
#include <stdlib.h>
#include "port.h"

#define BREAK 200                           // ms without movement
#define FAR 10                              // counts: a third of a millimetre of a ball with 800 to the inch

static uint32_t typed_at;
static bool typed;

void hand_types(void) {
    typed_at = port_now();
    typed = true;
}

bool hand_is_typing(uint16_t ms) {
    typed = typed && port_now() - typed_at < UINT16_MAX;        // the clock goes round
    return typed && port_now() - typed_at < ms;
}

bool hand_points(uint8_t half, int32_t x, int32_t y) {
    static struct {
        uint32_t at;
        int32_t far;
    } moves[2];
    if (port_now() - moves[half].at > BREAK) moves[half].far = 0;
    moves[half].at = port_now();
    if (moves[half].far < FAR) moves[half].far += abs(x) + abs(y);
    return moves[half].far >= FAR;
}

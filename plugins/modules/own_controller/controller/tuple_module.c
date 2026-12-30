// See tuple_module.h.
#include "tuple_module.h"

static volatile uint8_t now[OWN_LENGTH] = {[OWN_ID] = OWN_MAGIC, [OWN_FLAGS] = OWN_NEW};
static volatile uint8_t told[OWN_TOLD_LENGTH];
static uint8_t said[OWN_LENGTH], at;            // while it is being read it stays as it was
static volatile bool news = true;
static volatile bool counting;                  // between the two bytes of a count, when nobody may read it

static void count(uint8_t where, int16_t by) {
    uint16_t to = (now[where] | now[where + 1] << 8) + by;
    counting = true;
    now[where] = to;
    now[where + 1] = to >> 8;
    counting = false;
}

static void set(uint8_t where, uint8_t bit, bool on) {
    now[where] = on ? now[where] | 1 << bit : now[where] & ~(1 << bit);
    news = true;
}

void tuple_moves(int16_t x, int16_t y) {
    count(OWN_X, x);
    count(OWN_Y, y);
    news = true;
}

void tuple_scrolls(int16_t h, int16_t v) {
    count(OWN_H, h);
    count(OWN_V, v);
    news = true;
}

void tuple_clicks(int8_t clockwise) {
    now[OWN_CLICKS] += clockwise;
    news = true;
}

void tuple_button(uint8_t button, bool down) { set(OWN_BUTTONS, button, down); }
void tuple_key(uint8_t key, bool down) { set(OWN_PRESSED, key, down); }

uint8_t tuple_layer(void) { return told[OWN_TOLD_LAYER]; }
bool tuple_caps(void) { return told[OWN_TOLD_FLAGS] & OWN_CAPS; }
bool tuple_lit(void) { return told[OWN_TOLD_FLAGS] & OWN_LIT; }
bool tuple_turned(void) { return told[OWN_TOLD_FLAGS] & OWN_TURNED; }

void tuple_begins(void) {
    at = 0;
    if (counting) return;                       // it hears the same as last time, and what is new right after that
    for (uint8_t i = 0; i < OWN_LENGTH; i++) said[i] = now[i];
}

uint8_t tuple_next(void) {
    uint8_t byte = at < OWN_LENGTH ? said[at] : 0;
    if (++at == OWN_LENGTH) {                   // unless something else has happened meanwhile
        news = false;
        for (uint8_t i = 0; i < OWN_LENGTH; i++) news |= said[i] != now[i];
    }
    return byte;
}

void tuple_told(const uint8_t *data, uint8_t count) {
    if (count != OWN_TOLD_LENGTH) return;
    for (uint8_t i = 0; i < count; i++) told[i] = data[i];
    now[OWN_FLAGS] &= ~OWN_NEW;
}

bool tuple_has_news(void) { return news; }

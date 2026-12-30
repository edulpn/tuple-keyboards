// See screen.h.
#include "screen.h"
#include <string.h>
#include "bay.h"
#include "font.h"
#include "wait.h"

#define ADDRESS 0x3C
#define COMMANDS 0x00                       // what the bytes after this one are
#define DOTS 0x40
#define WIDTH 128
#define MAX_PAGES 8                         // rows of characters, 8 dots high
#define AT_ONCE 16                          // bytes, half a millisecond
#define RETRY_MS 1000                       // after it didn't answer
#define TRIES 10                            // after which nobody waits for it until it is to go on again

static uint8_t pages;                       // 0: there is none
static bool turned, lit = true;
static bool is_ours;                        // it has been told to go dark since it last failed to answer: it may have shown anything
static bool is_switched;                    // on or off, as it should be
static uint8_t tries;                       // that failed since it last answered
static wait_t next;
static uint8_t starts_at;                   // the column of the first dot, of 132 on an SH1106
static uint8_t layer;
static bool caps, stale;                    // what it says is from before
static uint8_t dots[MAX_PAGES][WIDTH];
static uint16_t sent;                       // of those bytes

static bool command(const uint8_t *bytes, uint8_t count) {
    uint8_t message[32] = {COMMANDS};
    memcpy(message + 1, bytes, count);
    return port_i2c_write(ADDRESS, message, count + 1);
}

static bool switch_to(bool on) {
    return command((const uint8_t[]){on ? 0xAF : 0xAE}, 1);
}

// Screens of 64 rows are sold with either controller, often without saying which. Their status differs in its lower half.
static bool ask_which(bool *is_1106) {
    uint8_t status;
    if (!port_i2c_read(ADDRESS, (const uint8_t[]){COMMANDS}, 1, &status, 1)) return false;
    *is_1106 = (status & 0x0F) == 0x08 || (status & 0x0F) == 0;
    return true;
}

// Before each picture, as it may have lost them: a supply that fails for a moment leaves a screen that answers, and shows nothing.
static bool set_up(void) {
    const uint8_t small = pages <= 4;
    bool is_1106 = false;
    if (!small && !ask_which(&is_1106)) return false;
    starts_at = is_1106 ? 2 : 0;
    const uint8_t settings[] = {
        0xD5, 0x80, 0xA8, 8 * pages - 1, 0xD3, 0x00, 0x40, 0xDA, small ? 0x02 : 0x12,
        0xD9, 0xF1, 0xDB, 0x40,
        turned ? 0xA0 : 0xA1, turned ? 0xC0 : 0xC8,
        0x81, 0x8F, 0xA4, 0xA6,
        is_1106 ? 0xAD : 0x8D, is_1106 ? 0x8B : 0x14,           // its supply is made on the screen
        0x20, 0x02,                         // a page at a time, which is all that an SH1106 can. So it doesn't know this
    };
    return command(settings, sizeof(settings) - (is_1106 ? 2 : 0));
}

static uint8_t doubled(uint8_t four_dots) {
    uint8_t out = 0;
    for (uint8_t i = 0; i < 4; i++)
        if (four_dots >> i & 1) out |= 3 << 2 * i;
    return out;
}

// `size` 2 is twice as large, on two pages
static void draw(uint8_t page, const char *text, uint8_t size) {
    for (uint8_t x = 0; *text && x + (FONT_WIDTH + 1) * size <= WIDTH; text++, x += (FONT_WIDTH + 1) * size) {
        const uint8_t *columns = font[(*text < FONT_FIRST || *text > FONT_LAST ? '?' : *text) - FONT_FIRST];
        for (uint8_t i = 0; i < FONT_WIDTH * size; i++) {
            uint8_t column = columns[i / size];
            dots[page][x + i] = size == 1 ? column : doubled(column & 0x0F);
            if (size == 2) dots[page + 1][x + i] = doubled(column >> 4);
        }
    }
}

static void draw_all(void) {
    memset(dots, 0, sizeof(dots));
    draw(0, screen_title, 1);
    if (layer < screen_layer_count) draw(pages / 2 - 1, screen_layers[layer], 2);
    if (caps) draw(pages - 1, "CAPS LOCK", 1);
    stale = is_switched = false;
    sent = 0;
}

void screen_start(uint8_t height, bool on_rhs) {
    pages = height / 8;
    turned = on_rhs;
    stale = true;
    is_ours = false;
    tries = 0;
}

void screen_show(uint8_t now_layer, bool now_caps) {
    stale |= now_layer != layer || now_caps != caps;
    layer = now_layer;
    caps = now_caps;
}

void screen_light(bool on) {
    if (on == lit) return;
    lit = on;
    is_switched = false;
    stale |= on;
    if (on) tries = 0;
}

static bool send_some(void) {
    uint8_t page = sent / WIDTH, column = sent % WIDTH, message[1 + AT_ONCE] = {DOTS};
    memcpy(message + 1, &dots[page][column], AT_ONCE);
    uint8_t at = column + starts_at;
    if (!command((const uint8_t[]){0xB0 | page, at & 0x0F, 0x10 | at >> 4}, 3)) return false;
    if (!port_i2c_write(ADDRESS, message, sizeof(message))) return false;
    sent += AT_ONCE;
    return true;
}

static bool is_sent(void) {
    return sent >= pages * WIDTH;
}

static bool go_on(void) {
    if (!is_ours && !switch_to(false)) return false;
    is_ours = true;
    if (stale) {
        if (!set_up()) return false;
        draw_all();
    }
    if (!is_sent()) return send_some();
    return is_switched = switch_to(lit);
}

static bool has_work(void) {
    return pages && tries < TRIES && (stale || !is_sent() || !is_switched);
}

uint16_t screen_rest(void) {
    if (!has_work()) return FOREVER;
    return tries ? wait_left(&next) : 0;
}

void screen_task(void) {
    if (screen_rest()) return;
    if (go_on()) {
        tries = 0;
        return;
    }
    tries++;
    wait_for(&next, RETRY_MS);
    stale = true;
    is_ours = false;
}

void screen_sleep(void) {
    if (pages) switch_to(false);
    pages = 0;
}

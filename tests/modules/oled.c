// An SSD1306 or an SH1106, as far as the driver uses it: whether it is lit, which way up it is, and what is in its memory.
#include <stdio.h>
#include <string.h>
#include "bench.h"

#define FIRST (sh1106 ? 2 : 0)              // of its columns that has dots: an SH1106 has 132, and the glass is in the middle

static uint8_t dots[8][132];
static bool sh1106;
static bool lit, charged, page_mode, segments_turned, rows_turned;
static int page, column, height;

void screen_in(bool is_1106) { sh1106 = page_mode = is_1106; }

void screen_loses_power(void) {
    memset(dots, 0x55, sizeof(dots));       // whatever it wakes up with
    lit = charged = segments_turned = rows_turned = false;
    page_mode = sh1106;                     // it has no other
}

static int more(uint8_t command) {          // bytes that belong to it
    switch (command) {
    case 0x20: case 0x81: case 0x8D: case 0xA8: case 0xAD: case 0xD3: case 0xD5: case 0xD9: case 0xDA: case 0xDB: return 1;
    }
    return 0;
}

static void obeys(uint8_t command, uint8_t value) {
    if (command == 0xAE || command == 0xAF) lit = command & 1;
    else if (command == (sh1106 ? 0x8D : 0xAD) || (sh1106 && command == 0x20)) stop("the other screen's command");
    else if (command == 0x8D) charged = value == 0x14;
    else if (command == 0xAD) charged = value == 0x8B;
    else if (command == 0x20) page_mode = value == 2;
    else if (command == 0xA8) height = value + 1;
    else if (command == 0xA0 || command == 0xA1) segments_turned = command & 1;
    else if (command == 0xC0 || command == 0xC8) rows_turned = command == 0xC8;
    else if (command >= 0xB0 && command <= 0xB7) page = command & 7;
    else if (command <= 0x0F) column = (column & 0xF0) | command;
    else if (command <= 0x1F) column = (command & 0x0F) << 4 | (column & 0x0F);
    if (lit && !charged) stop("the screen is on without its supply");
}

bool screen_written(const uint8_t *data, uint8_t count) {
    if (data[0] == 0x40) {
        if (!page_mode) stop("the dots go somewhere else");
        for (int i = 1; i < count; i++, column++) {
            if (column < FIRST || column > FIRST + 127) stop("beyond the screen's edge");
            dots[page][column] = data[i];
        }
        return true;
    }
    if (data[0] != 0x00) stop("neither a command nor dots");
    for (int i = 1; i < count; i += 1 + more(data[i])) obeys(data[i], i + 1 < count ? data[i + 1] : 0);
    return true;
}

bool screen_read(uint8_t *into, uint8_t count) {          // its status, which is all that it says
    memset(into, (lit ? 0 : 0x40) | (sh1106 ? 0x08 : 0x03), count);
    return true;
}

// "dark", or the way up and its rows of dots, a # for each that is on
void module_says_screen(void) {
    if (!lit) {
        puts("dark");
        return;
    }
    printf("%s %d\n", segments_turned && rows_turned ? "lhs" : !segments_turned && !rows_turned ? "rhs" : "mirrored", height);
    for (int y = 0; y < height; y++, putchar('\n'))
        for (int x = 0; x < 128; x++) putchar(dots[y / 8][FIRST + x] >> y % 8 & 1 ? '#' : '.');
}

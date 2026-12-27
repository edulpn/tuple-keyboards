// See serial.h.
#include "serial.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "cartridge.h"
#include "chip.h"
#include "pointer.h"

#define LINE_MAX_LENGTH 80                  // "w 0000 " and a page

static char line[LINE_MAX_LENGTH + 1];
static uint8_t used;
static bool too_long;

static const char *status(void) {
    static const char *const names[] = {"none", "reading", "running", "blank", "newer", "damaged", "wrong"};
    if (cartridge_state() != CARTRIDGE_RUNNING || !pointer_is_starting()) return names[cartridge_state()];
    return pointer_is_silent() ? "silent" : "starting";
}

static void answer_status(void) {
    char text[80];
    uint16_t length;
    const uint8_t *bytes = cartridge_bytes(&length);
    const description_t *description = cartridge_description();
    snprintf(text, sizeof(text), "cartridge %d %s %s %u %04x %.*s\n", DESCRIPTION_FORMAT, cartridge_is_turned() ? "rhs" : "lhs",
             status(), length, length ? bytes[6] | bytes[7] << 8 : 0, description ? description->name_length : 0, description ? description->name : "");
    port_say(text);
}

static void answer_read(uint16_t at, const char *count_text) {
    uint8_t data[CHIP_PAGE];
    unsigned long count = strtoul(count_text, NULL, 16);
    char text[8 + 2 * CHIP_PAGE];
    if (!count || count > sizeof(data)) {
        port_say("error: 1 to 20 bytes\n");
        return;
    }
    if (!chip_read(at, data, count)) {
        port_say("error: no chip\n");
        return;
    }
    int end = snprintf(text, sizeof(text), "%04x ", at);
    for (uint8_t i = 0; i < count; i++) end += snprintf(text + end, sizeof(text) - end, "%02x", data[i]);
    snprintf(text + end, sizeof(text) - end, "\n");
    port_say(text);
}

static int8_t digit(char character) {
    const char *const digits = "0123456789abcdef", *found = character ? strchr(digits, character) : NULL;
    return found ? found - digits : -1;
}

static void answer_write(uint16_t at, const char *hex) {
    uint8_t data[CHIP_PAGE], count = strlen(hex) / 2;
    if (strlen(hex) % 2 || !count || strlen(hex) > 2 * CHIP_PAGE) {
        port_say("error: 1 to 20 bytes\n");
        return;
    }
    for (uint8_t i = 0; i < count; i++) {
        int8_t upper = digit(hex[2 * i]), lower = digit(hex[2 * i + 1]);
        if (upper < 0 || lower < 0) {
            port_say("error: not hexadecimal\n");
            return;
        }
        data[i] = upper << 4 | lower;
    }
    port_say(chip_write(at, data, count) ? "ok\n" : "error: not written\n");
}

static void answer(void) {
    char *rest = line + 1;
    if (!strcmp(line, "?")) {
        answer_status();
    } else if ((line[0] == 'r' || line[0] == 'w') && line[1] == ' ') {
        uint16_t at = strtoul(rest, &rest, 16);
        while (*rest == ' ') rest++;
        if (line[0] == 'r') answer_read(at, rest);
        else answer_write(at, rest);
    } else {
        port_say("error: ?, r or w\n");
    }
}

void serial_receive(char character) {
    if (character != '\n' && character != '\r') {
        if (used < LINE_MAX_LENGTH) line[used++] = character;
        else too_long = true;
        return;
    }
    line[used] = 0;
    if (too_long) port_say("error: too long\n");
    else if (used) answer();
    used = 0;
    too_long = false;
}

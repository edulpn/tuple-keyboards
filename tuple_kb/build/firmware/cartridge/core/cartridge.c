// See cartridge.h.
#include "cartridge.h"
#include <stddef.h>
#include <string.h>
#include "chip.h"
#include "knobs.h"
#include "pointer.h"

#define READ_AT_ONCE 32                     // bytes: under a millisecond of the bus, so that the keys don't wait
#define SOON 5                              // ms
#define KNOB_WAIT 50                        // ms: a cartridge that is lifted has lost all its contacts by then
#define SWAP 10000                          // ms after one was taken out in which the next one is likely
#define SWAP_LOOKS 100                      // ms between two looks meanwhile

static uint8_t bytes[DESCRIPTION_MAX];
static uint16_t length, have;               // of the description, and how much of it has been read
static description_t description;
static cartridge_state_t state;
static bool is_turned, missed, knob_waits, had_one;
static uint8_t changes;
static uint16_t look_every = 500;
static uint32_t next_look, ended_at;

static uint16_t until(uint32_t time) {
    int32_t left = time - port_now();
    return left > 0 ? left : 0;
}

static void look_after(uint16_t ms) {
    next_look = port_now() + ms;
}

static uint16_t pause(void) {
    had_one = had_one && port_now() - ended_at < SWAP;
    return had_one && look_every > SWAP_LOOKS ? SWAP_LOOKS : look_every;
}

static void release_lines(void) {
    for (line_t line = 0; line < LINES; line++) port_release(line);
}

void cartridge_init(bool turned) {
    is_turned = turned;
    release_lines();
    look_after(0);
}

static void stop(cartridge_state_t why) {
    if (state == CARTRIDGE_RUNNING) {
        pointer_stop();
        knobs_stop();
        release_lines();
        changes++;
        had_one = true;
        ended_at = port_now();
        look_after(pause());
    }
    knob_waits = false;
    state = why;
}

static void run(void) {
    state = CARTRIDGE_RUNNING;
    changes++;
    for (uint8_t i = 0; i < description.column_count; i++) port_input_high(description.columns[i]);
    knobs_start(&description);
    pointer_start(&description, is_turned);
}

static void take(description_error_t error) {
    static const cartridge_state_t states[] = {
        [DESCRIPTION_GOOD] = CARTRIDGE_RUNNING, [DESCRIPTION_BLANK] = CARTRIDGE_BLANK, [DESCRIPTION_NEWER] = CARTRIDGE_NEWER,
        [DESCRIPTION_DAMAGED] = CARTRIDGE_DAMAGED, [DESCRIPTION_WRONG] = CARTRIDGE_WRONG};
    if (error) stop(states[error]);
    else run();
}

static void read_on(void) {
    uint8_t count = length - have < READ_AT_ONCE ? length - have : READ_AT_ONCE;
    if (!chip_read(have, bytes + have, count)) {
        stop(CARTRIDGE_NONE);
        return;
    }
    have += count;
    if (have == length) take(description_parse(bytes, length, &description));
}

static void start_reading(const uint8_t *header) {
    stop(CARTRIDGE_READING);
    memcpy(bytes, header, DESCRIPTION_HEADER);
    length = description_length(header);
    have = DESCRIPTION_HEADER;
    description_error_t error = description_check_header(header);
    if (error) take(error);
}

// A chip that didn't answer once is asked again before its cartridge is stopped.
static void not_there(void) {
    if (state == CARTRIDGE_RUNNING && !missed) {
        missed = true;
        look_after(SOON);
        return;
    }
    stop(CARTRIDGE_NONE);
}

static void look(void) {
    uint8_t header[DESCRIPTION_HEADER];
    look_after(pause());
    if (!chip_read(0, header, sizeof(header))) {
        not_there();
        return;
    }
    missed = false;
    if (state != CARTRIDGE_RUNNING || memcmp(header, bytes, sizeof(header))) {
        start_reading(header);
        return;
    }
    pointer_check();
    knobs_confirm();
    knob_waits = false;
}

// The contacts of a knob that is lifted out open one after the other, as if it turned. So it is only believed once the chip is still there.
static void look_at_knobs(void) {
    if (!knobs_task() || knob_waits) return;
    knob_waits = true;
    look_after(KNOB_WAIT);
}

void cartridge_task(void) {
    if (state == CARTRIDGE_READING && have < length) read_on();
    else if (!until(next_look)) look();
    if (state != CARTRIDGE_RUNNING) return;
    look_at_knobs();
    if (!pointer_task()) look_after(0);     // perhaps it has just been taken out
}

void cartridge_look_every(uint16_t ms) {
    look_every = ms;
    if (until(next_look) > ms) look_after(ms);
}

// The 3.3 V may be switched off next. A line that is held high would then feed the cartridge, and only the keys' lines have nothing there
// that takes it.
void cartridge_sleep(void) {
    uint8_t keys = 0;
    if (state == CARTRIDGE_RUNNING) {
        pointer_sleep();
        knobs_stop();
        for (uint8_t i = 0; i < description.column_count; i++) keys |= 1 << description.columns[i];
    }
    for (line_t line = 0; line < LINES; line++)
        if (!(keys >> line & 1)) port_release(line);
}

bool cartridge_is_turned(void) {
    return is_turned;
}

cartridge_state_t cartridge_state(void) {
    return state;
}

uint8_t cartridge_changes(void) {
    return changes;
}

const description_t *cartridge_description(void) {
    return state == CARTRIDGE_RUNNING ? &description : NULL;
}

const uint8_t *cartridge_bytes(uint16_t *count) {
    *count = state == CARTRIDGE_RUNNING ? length : 0;
    return bytes;
}

uint8_t cartridge_columns(void) {
    uint8_t pressed = 0;
    if (state != CARTRIDGE_RUNNING) return 0;
    for (uint8_t i = 0; i < description.column_count; i++) pressed |= !port_read(description.columns[i]) << i;
    return pressed;
}

uint16_t cartridge_rest(void) {
    if (state == CARTRIDGE_READING) return 0;
    uint16_t look = until(next_look), pointing = state == CARTRIDGE_RUNNING ? pointer_rest() : look;
    return look < pointing ? look : pointing;
}

uint8_t cartridge_lines(void) {
    if (state != CARTRIDGE_RUNNING) return 0;
    uint8_t lines = pointer_lines() | knobs_lines();
    for (uint8_t i = 0; i < description.column_count; i++) lines |= 1 << description.columns[i];
    return lines;
}

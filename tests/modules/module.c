// The module port of a half as a controller finds it, with a simulated module on it: see bench.h. The plain ones are here.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bench.h"
#include "tuple_module.h"

long long now;
bool level[LINES], output[LINES];
bool there = true, loose, mute;
static bool pulled_up[LINES], pulled_down[LINES], released[LINES];

// What holds its lines, written down apart from the plugins. A module with neither a ball nor a pad has a resistor to ground there
typedef struct {
    const char *name;
    bool ball, pad, low_miso, high_miso, low_cs, knob, screen, is_1106, pulls;       // on the lines of its contacts
    chip_t chip;
} kind_t;

static const kind_t kinds[] = {
    {.name = "none"}, {.name = "trackball-34", .ball = true}, {.name = "trackpad-tps43", .pad = true}, {.name = "knob-ec11", .low_miso = true, .knob = true},
    {.name = "knob-oled", .low_cs = true, .knob = true, .screen = true}, {.name = "keys-choc4", .low_miso = true, .low_cs = true},
    {.name = "switches-4", .high_miso = true, .low_cs = true, .pulls = true},
    {.name = "screen-13", .high_miso = true, .screen = true, .is_1106 = true}, {.name = "screen-13-ssd1306", .high_miso = true, .screen = true},
    {.name = "sliders-4", .high_miso = true, .chip = ADC}, {.name = "dial-as5600", .high_miso = true, .chip = DIAL},
    {.name = "own-controller", .high_miso = true, .chip = CONTROLLER},
    {.name = "knob-bad-joint", .knob = true},                   // at its resistor
    {.name = "unknown", .high_miso = true},
};
static const kind_t *kind = kinds;
static bool pressed[LINES];
static int knob_at, knob_to;                    // in changes of its contacts

void stop(const char *why) {
    printf("stopped: %s at %lld us\n", why, now / 1000);
    exit(1);
}

void at_least(long long since, long long ns, const char *what) {
    if (now - since < ns) stop(what);
}

static bool unfed;                          // the controller has switched the module's 3V3 off, as it does for its long sleep

static void change(line_t line, bool high) {
    if (level[line] == high) return;
    level[line] = high;
    if (kind->ball) ball_line(line, high);
    if (kind->pad) pad_line(line, high);
}

void module_input(line_t line) {
    output[line] = pulled_up[line] = pulled_down[line] = released[line] = false;
}

void module_release(line_t line) {
    module_input(line);
    released[line] = true;
}

void module_input_high(line_t line) {
    module_input(line);
    pulled_up[line] = true;
    change(line, true);
}

void module_input_low(line_t line) {
    module_input(line);
    pulled_down[line] = true;
    change(line, false);
}

// The ball's sensor has one line for its data, so a resistor joins two of the port's. It is much weaker than an output and much stronger
// than a pull-up.
static bool tied(line_t line) {
    if (output[LINE_MOSI]) stop("the other end of that line is driven");
    if ((pulled_up[LINE_MISO] || pulled_up[LINE_MOSI]) && (pulled_down[LINE_MISO] || pulled_down[LINE_MOSI])) stop("two pulls on one line");
    return !pulled_down[line];
}

// What the module joins to a line by itself: 0 or 1, or -1 for nothing
static int held(line_t line) {
    if (unfed && ((line == LINE_MISO && kind->high_miso) || (kind->pulls && line != LINE_CS))) return 0;       // drained by what else has no supply
    if ((line == LINE_MISO && kind->low_miso) || (line == LINE_CS && kind->low_cs) || pressed[line]) return 0;
    if ((line == LINE_MISO && kind->high_miso) || (kind->pulls && line != LINE_CS)) return 1;
    if (kind->chip == CONTROLLER && line == LINE_GPIO1 && !mute && tuple_has_news()) return 0;
    if (!kind->knob || (line != LINE_GPIO1 && line != LINE_GPIO2)) return -1;
    int contacts = (int[]){3, 2, 0, 1}[knob_at & 3];            // both open at a click, or both closed. Clockwise A is first, as QMK has it
    return contacts >> (line == LINE_GPIO2) & 1;
}

void module_output(line_t line, bool high) {
    if (kind->low_miso || kind->high_miso || kind->low_cs) stop("a line that the module holds is driven");
    if (high && !held(line)) stop("an output is joined to ground");
    module_input(line);
    output[line] = true;
    change(line, high);
}

void module_write(line_t line, bool high) {
    if (!output[line]) stop("a line that isn't an output yet");
    change(line, high);
}

bool module_reads(line_t line) {
    if (released[line]) stop("a line that was let go of is read");
    if (loose) return line != LINE_GPIO1;           // it says that there is news, and what it says is all ones
    if (!there) return !pulled_down[line];
    if (held(line) >= 0) return held(line);
    if (kind->ball && line == LINE_CS && !output[line]) return true;                    // it may well hold its own select high
    if (kind->ball && line == LINE_MISO && !output[LINE_CS]) return tied(line);
    if (pulled_down[line] && (line == LINE_MISO || line == LINE_CS)) return false;      // a chip that isn't meant leaves them alone
    return kind->ball ? ball_reads(line) : kind->pad ? pad_reads(line) : !pulled_down[line];
}

static int fails;                           // transfers on I2C that go wrong from now on

static bool bus(uint8_t address, int bytes) {
    now += there ? bytes * 22500LL : 2000000;       // the longest that a firmware waits for it
    if (fails && there) return fails--, false;
    return there && !mute && (kind->chip ? chip_has(kind->chip, address) : kind->screen ? address == 0x3C : kind->pad && address == 0x74);
}

bool module_i2c_write(uint8_t address, const uint8_t *data, uint8_t count) {
    if (!bus(address, count)) return false;
    return kind->chip ? chip_written(kind->chip, data, count) : kind->screen ? screen_written(data, count) : pad_written(data, count);
}

bool module_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count) {
    if (!bus(address, from_count + count)) return false;
    return kind->chip ? chip_read(kind->chip, from, into, count) : kind->screen ? screen_read(into, count) : pad_read(from, into, count);
}

void module_waits(uint32_t us) {
    now += us ? (us - 1) * 1000LL : 0;
}

void module_in(const char *name) {
    memset(level, true, sizeof(level));
    memset(pulled_up, true, sizeof(pulled_up));                 // as QMK leaves the pins that it has no use for
    for (size_t i = 0; i < sizeof(kinds) / sizeof(kinds[0]); i++)
        if (!strcmp(kinds[i].name, name)) kind = &kinds[i];
    if (strcmp(kind->name, name)) stop("no module is called that");
    there = strcmp(name, "none");
    if (kind->ball) ball_in();
    if (kind->pad) pad_in();
    if (kind->screen) screen_in(kind->is_1106);
}

void module_presses(line_t line, bool down) {
    pressed[line] = down;
}

void module_turns(int changes) {
    knob_to += changes;
}

void module_goes_on(void) {
    knob_at += (knob_to > knob_at) - (knob_to < knob_at);
}

void module_loses_power(void) {
    if (kind->ball) ball_loses_power();
    if (kind->pad) pad_loses_power();
    if (kind->screen) screen_loses_power();
    chips_lose_power();
}

bool module_does(const char *what) {
    int a, b;
    if (!strcmp(what, "slide") && scanf("%d %d", &a, &b) == 2) slider_goes(a, b);
    else if (!strcmp(what, "dial") && scanf("%d", &a)) dial_turns(a);
    else if (!strcmp(what, "own_move") && scanf("%d %d", &a, &b) == 2) tuple_moves(a, b);
    else if (!strcmp(what, "own_scroll") && scanf("%d %d", &a, &b) == 2) tuple_scrolls(a, b);
    else if (!strcmp(what, "own_turn") && scanf("%d", &a)) tuple_clicks(a);
    else if (!strcmp(what, "own_button") && scanf("%d %d", &a, &b) == 2) tuple_button(a, b);
    else if (!strcmp(what, "own_key") && scanf("%d %d", &a, &b) == 2) tuple_key(a, b);
    else if (!strcmp(what, "fail") && scanf("%d", &fails)) return true;
    else if (!strcmp(what, "supply") && scanf("%d", &a)) unfed = !a;
    else if (!strcmp(what, "own_half") && scanf("%d", &a)) own_module_moves_half(a);
    else if (!strcmp(what, "own_told")) printf("%d %d %d %d\n", tuple_layer(), tuple_caps(), tuple_lit(), tuple_turned());
    else return false;
    return true;
}

int module_register(int at) {
    return kind->ball ? ball_register(at) : kind->chip ? chip_register(at) : pad_register(at);
}

int module_floats(void) {
    int lines = 0;
    for (int line = 0; line < LINES; line++)
        lines += held(line) < 0 && !output[line] && !pulled_up[line] && !pulled_down[line] && !released[line];
    return lines;
}

int module_fed(void) {
    int lines = 0;
    for (int line = 0; line < LINES; line++) lines += output[line] || pulled_up[line] || pulled_down[line];
    return lines;
}

// The module port, the memory chip, keys and knobs, and the commands a test gives, one per line on stdin:
//   plug KIND HEX      puts in a cartridge with that description: keys, ball, pad or i2c, by what is on it
//   unplug             takes it out        run MS      lets time pass, with the firmware's code running
//   press COLUMN ROW   and `release`       line LINE 0|1   what a knob does to its contacts      volts LINE N  0 to 1023
//   move X Y           the ball            pad ONE TWO FINGERS X Y   what the trackpad reports
//   power              it fails for a moment, for the sensor      busy N   the bus fails N times      sleep
//   register AT V      of the I2C sensor, which counts what is written to it
//   serial TEXT        a line from the computer
//   other LENGTH CRC   what the other half says it has      gave FROM HEX   and the bytes it sends
// And what it asks: state, keys, knob N, pointer, effect LAYER SLOT, bus, lines, get AT (a sensor's register), wants (which bytes of
// the other half's description are missing) and theirs (its name).
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bench.h"
#include "cartridge.h"
#include "chip.h"
#include "knobs.h"
#include "other.h"
#include "pointer.h"
#include "serial.h"

#define SOME_SENSOR 0x63
#define CHIP_SIZE 4096
#define WRITING 5000000LL                   // ns

typedef enum { NOTHING, KEYS, BALL, PAD, I2C } kind_t;

long long now;
bool level[LINES], output[LINES];

static kind_t kind;
static uint8_t chip[CHIP_SIZE], sensor[256];
static long long chip_ready = NEVER;
static int volts[LINES], fails, on_bus, row;
static bool closed[LINES], pressed[LINES][MAX_ROWS], released[LINES];
bool pulled[LINES];

void stop(const char *why) {
    printf("stopped: %s at %lld us\n", why, now / 1000);
    exit(1);
}

void at_least(long long since, long long ns, const char *what) {
    if (now - since < ns) stop(what);
}

// ---- what the code sees

static void change(line_t line, bool high) {
    if (output[line] && kind == KEYS) stop("a line is driven that the cartridge's keys can short");
    if (level[line] == high) return;
    level[line] = high;
    if (kind == BALL) ball_line(line, high);
    if (kind == PAD) pad_line(line, high);
}

void port_release(line_t line) {
    output[line] = pulled[line] = false;
    released[line] = true;
}

void port_input(line_t line) {
    output[line] = released[line] = pulled[line] = false;
}

void port_input_high(line_t line) {
    output[line] = released[line] = false;
    pulled[line] = true;
    change(line, true);
}

void port_output(line_t line, bool high) {
    if (cartridge_state() != CARTRIDGE_RUNNING) stop("a line is driven without a description");
    output[line] = true;
    released[line] = pulled[line] = false;
    change(line, high);
}

void port_write(line_t line, bool high) {
    if (!output[line]) stop("a line that isn't an output yet");
    change(line, high);
}

bool port_read(line_t line) {
    if (kind == BALL) return ball_reads(line);
    if (kind == PAD) return pad_reads(line);
    return !closed[line] && !(row < MAX_ROWS && pressed[line][row]);
}

int16_t port_analog(line_t line) {
    return volts[line];
}

static bool bus_works(void) {
    on_bus++;
    if (kind != NOTHING && !fails) return true;
    if (fails) fails--;
    now += 2000000;                         // the longest that a firmware waits for it
    return false;
}

static bool chip_answers(void) {
    return kind != NOTHING && now >= chip_ready;
}

bool port_i2c_write(uint8_t address, const uint8_t *data, uint8_t count) {
    if (!bus_works()) return false;
    now += count * 22500LL;
    if (address == 0x74 && kind == PAD) return pad_written(data, count);
    if (address == SOME_SENSOR && kind == I2C) {
        for (int i = 1; i < count; i++) sensor[(data[0] + i - 1) % sizeof(sensor)] = data[i];
        return true;
    }
    if (address != CHIP_ADDRESS || !chip_answers()) return false;
    int at = data[0] << 8 | data[1];
    for (int i = 0; i < count - 2; i++) chip[(at & ~(CHIP_PAGE - 1)) + (at + i) % CHIP_PAGE] = data[2 + i];
    chip_ready = now + WRITING;
    return true;
}

bool port_i2c_read(uint8_t address, const uint8_t *from, uint8_t from_count, uint8_t *into, uint8_t count) {
    if (!bus_works()) return false;
    now += (from_count + count) * 22500LL;
    if (address == 0x74 && kind == PAD) return pad_read(from, into, count);
    if (address == SOME_SENSOR && kind == I2C) {
        for (int i = 0; i < count; i++) into[i] = sensor[(from[0] + i) % sizeof(sensor)];
        return true;
    }
    if (address != CHIP_ADDRESS || !chip_answers()) return false;
    memcpy(into, chip + (from[0] << 8 | from[1]), count);
    return true;
}

void port_wait_us(uint16_t us) {
    now += us ? (us - 1) * 1000LL : 0;
}

uint32_t port_now(void) {
    return now / 1000000;
}

void port_say(const char *text) {
    fputs(text, stdout);
}

// ---- what a test does

static void plug(const char *name, const char *hex) {
    static const char *const names[] = {"nothing", "keys", "ball", "pad", "i2c"};
    memset(chip, 0xFF, sizeof(chip));
    for (int i = 0; hex[2 * i] && hex[2 * i + 1]; i++) sscanf(hex + 2 * i, "%2hhx", &chip[i]);
    for (kind = KEYS; strcmp(names[kind], name); kind++)
        if (kind == I2C) stop("no such cartridge");
    for (line_t line = 0; line < LINES; line++)
        if (output[line]) stop("a cartridge goes in while the controller drives its lines");
    memset(level, true, sizeof(level));
    if (kind == BALL) ball_in();
    if (kind == PAD) pad_in();
}

static void run(int ms) {
    for (long long end = now + ms * 1000000LL; now < end; now += 1000000) cartridge_task();
}

static void print_keys(void) {
    const description_t *description = cartridge_description();
    for (row = 0; row < MAX_ROWS; row++)
        for (int column = 0; column < MAX_COLUMNS; column++)
            if (cartridge_columns() >> column & 1) printf("%d ", description_slot(description, row, column));
    printf("\n");
}

static void print_lines(void) {
    for (line_t line = 0; line < LINES; line++) printf("%s", released[line] ? "-" : output[line] ? "o" : "i");
    printf("\n");
}

static void print_pulls(void) {
    for (line_t line = 0; line < LINES; line++) printf("%s", pulled[line] ? "+" : "-");
    printf("\n");
}

static void print_wants(void) {
    uint16_t from;
    if (other_wants(&from)) printf("%d\n", from);
    else printf("-\n");
}

static void print_theirs(void) {
    const description_t *description = other_description();
    printf("%.*s\n", description ? description->name_length : 1, description ? description->name : "-");
}

static void print_effect(int layer, int slot) {
    const description_t *description = cartridge_description();
    effect_t effect = description_effect(description, layer, slot, false), turned = description_effect(description, layer, slot, true);
    printf("%d %d, turned %d %d\n", effect.kind, effect.value, turned.kind, turned.value);
}

static void print_register(int at) {
    printf("%d\n", kind == BALL ? ball_register(at) : kind == PAD ? pad_register(at) : sensor[at]);
}

static void ask(const char *what) {
    int a, b;
    if (!strcmp(what, "state")) serial_receive('?'), serial_receive('\n');
    else if (!strcmp(what, "keys")) print_keys();
    else if (!strcmp(what, "lines")) print_lines();
    else if (!strcmp(what, "pulls")) print_pulls();
    else if (!strcmp(what, "pointer")) printf("%d %d %d %d %d\n", pointer.x, pointer.y, pointer.h, pointer.v, pointer.buttons);
    else if (!strcmp(what, "bus")) printf("%d\n", on_bus);
    else if (!strcmp(what, "knob") && scanf("%d", &a)) printf("%d\n", knobs_take(a));
    else if (!strcmp(what, "get") && scanf("%i", &a)) print_register(a);
    else if (!strcmp(what, "effect") && scanf("%d %d", &a, &b) == 2) print_effect(a, b);
    else if (!strcmp(what, "wants")) print_wants();
    else if (!strcmp(what, "theirs")) print_theirs();
    else stop(what);
}

static void send(void) {
    char text[200];
    if (fgets(text, sizeof(text), stdin))
        for (char *one = text + 1; *one; one++) serial_receive(*one);
}

static void gave(int from, const char *hex) {
    uint8_t data[256], count = strlen(hex) / 2;
    for (int i = 0; i < count; i++) sscanf(hex + 2 * i, "%2hhx", &data[i]);
    other_gave(from, data, count);
}

static bool act(const char *what) {
    static char hex[2 * CHIP_SIZE + 1], name[16];
    int a, b, c, x, y;
    if (!strcmp(what, "plug") && scanf("%15s %8192s", name, hex) == 2) plug(name, hex);
    else if (!strcmp(what, "unplug")) kind = NOTHING, memset(pressed, 0, sizeof(pressed)), memset(closed, 0, sizeof(closed));
    else if (!strcmp(what, "run") && scanf("%d", &a)) run(a);
    else if (!strcmp(what, "press") && scanf("%d %d", &a, &b) == 2) pressed[a][b] = true;
    else if (!strcmp(what, "release") && scanf("%d %d", &a, &b) == 2) pressed[a][b] = false;
    else if (!strcmp(what, "line") && scanf("%d %d", &a, &b) == 2) closed[a] = !b, cartridge_task();
    else if (!strcmp(what, "volts") && scanf("%d %d", &a, &b) == 2) volts[a] = b;
    else if (!strcmp(what, "move") && scanf("%d %d", &a, &b) == 2) ball_moves(a, b);
    else if (!strcmp(what, "lift")) ball_lifts();
    else if (!strcmp(what, "pad") && scanf("%d %d %d %d %d", &a, &b, &c, &x, &y) == 5) pad_says(a, b, c, x, y);
    else if (!strcmp(what, "register") && scanf("%i %i", &a, &b) == 2) sensor[a] = b;
    else if (!strcmp(what, "power")) kind == BALL ? ball_loses_power() : pad_loses_power();
    else if (!strcmp(what, "busy") && scanf("%d", &a)) fails = a;
    else if (!strcmp(what, "sleep")) cartridge_sleep();
    else if (!strcmp(what, "serial")) send();
    else if (!strcmp(what, "other") && scanf("%d %x", &a, &b) == 2) other_has(a, b);
    else if (!strcmp(what, "gave") && scanf("%d %510s", &a, hex) == 2) gave(a, hex);
    else return false;
    return true;
}

int main(int count, char **arguments) {
    char what[16];
    setvbuf(stdout, NULL, _IOLBF, 0);       // a test may wait for each answer
    row = MAX_ROWS;                         // none is low
    cartridge_init(count > 1 && !strcmp(arguments[1], "turned"));
    while (scanf("%15s", what) == 1) {
        row = MAX_ROWS;
        if (!act(what)) ask(what);
    }
    return 0;
}

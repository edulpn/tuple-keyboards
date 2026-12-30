// The keys, the knob and the screen of one half under QMK: matrix lhs|rhs MODULE. The commands of a test, one per line on stdin:
//   key ROW COLUMN     goes down on the half, or up again         press LINE, release LINE, turn N     as for bench.c
//   layer N, caps 0|1  that are on           quiet MS         since the last key           room N           in QMK's queue of clicks
//   run MS             lets time pass        suspend MS       so does this, while the computer sleeps
//   master 0|1         whether the computer is on this half. It is, until this says otherwise
//   off BITS           QMK switches all layers but these off, and says which are on then: every key of a module is a layer here
// And what it asks: matrix (the bits of each row), clicks (that came out of the queue, 1 for clockwise), which (the same, and
// before each what was turned: 0 the knob, from 1 on the sliders), screen.
#include <stdio.h>
#include <string.h>
#include "bench.h"
#include "core/bay.h"
#include "encoder.h"
#include "quantum.h"

static const pin_t rows[] = HALF_ROWS, columns[] = HALF_COLUMNS, lines[] = MODULE_LINES;
static bool down[ARRAY_SIZE(rows)][ARRAY_SIZE(columns)], driven[32], high[32], pulled_up[32], on_lhs, caps;
static matrix_row_t matrix[ARRAY_SIZE(rows)];
static int room = 100, waiting, master = 1;
static struct { uint8_t which; bool clockwise; } clicks[100];
static uint32_t quiet;

layer_state_t layer_state, default_layer_state = 1;

void matrix_init_custom(void);
bool matrix_scan_custom(matrix_row_t *into);
void encoder_driver_task(void);

static int found(pin_t pin, const pin_t *among, int count) {
    for (int i = 0; i < count; i++)
        if (among[i] == pin) return i;
    return -1;
}
#define line_of(pin) found(pin, lines, LINES)

// ---- the pins: a key's diode lets its row pull its column low, and nothing the other way

void gpio_set_pin_input(pin_t pin) { if (line_of(pin) >= 0) module_input(line_of(pin)); else driven[pin] = pulled_up[pin] = false; }
void gpio_set_pin_input_low(pin_t pin) { if (line_of(pin) >= 0) module_input_low(line_of(pin)); else stop("a key's line is pulled low"); }
void gpio_set_pin_input_high(pin_t pin) {
    if (line_of(pin) >= 0) module_input_high(line_of(pin));
    else driven[pin] = false, pulled_up[pin] = true;
}
void gpio_set_pin_output(pin_t pin) {
    if (line_of(pin) >= 0) module_output(line_of(pin), high[pin]);
    else if (found(pin, rows, ARRAY_SIZE(rows)) < 0) stop("that is no row");
    else driven[pin] = true;
}
void gpio_write_pin(pin_t pin, bool to) {               // QMK sets the level first and makes it an output then
    high[pin] = to;
    if (line_of(pin) >= 0 && output[line_of(pin)]) module_write(line_of(pin), to);
}
void gpio_write_pin_high(pin_t pin) { gpio_write_pin(pin, true); }
void gpio_write_pin_low(pin_t pin) { gpio_write_pin(pin, false); }
bool gpio_read_pin(pin_t pin) {
    if (line_of(pin) >= 0) return module_reads(line_of(pin));
    if (pin == I2C1_SDA_PIN || pin == I2C1_SCL_PIN) return true;
    int column = found(pin, columns, ARRAY_SIZE(columns));
    if (column < 0 || !pulled_up[pin]) stop("nothing holds that line");
    for (size_t row = 0; row < ARRAY_SIZE(rows); row++)
        if (down[row][column] && driven[rows[row]] && !high[rows[row]]) return false;
    return true;
}
void wait_us(uint16_t us) { module_waits(us); }
uint32_t timer_read32(void) { return now / 1000000; }

// ---- the rest of QMK

bool is_keyboard_left(void) { return on_lhs; }
bool is_keyboard_master(void) { return master; }
bool encoder_queue_empty(void) { return !waiting; }
matrix_row_t matrix_get_row(uint8_t row) {
    int here = row - (on_lhs ? 0 : ARRAY_SIZE(rows));
    return here >= 0 && here < (int)ARRAY_SIZE(rows) ? matrix[here] : 0;
}
uint16_t keymap_key_to_keycode(uint8_t layer, keypos_t key) {
    if (layer || key.col < ARRAY_SIZE(columns)) stop("not a module's key in the first layer");
    return QK_MOMENTARY + 1 + key.row % ARRAY_SIZE(rows);
}
layer_state_t layer_state_set_user(layer_state_t state) { return state; }
led_t host_keyboard_led_state(void) { return (led_t){caps}; }
uint32_t last_input_activity_elapsed(void) { return quiet; }
bool encoder_queue_event(uint8_t index, bool way) {
    if (index / TURNS != !on_lhs) stop("not this half's knob");
    if (waiting >= room) return false;
    clicks[waiting].which = index % TURNS;
    clicks[waiting++].clockwise = way;
    return true;
}

static void run(int ms) {
    for (long long end = now + ms * 1000000LL; now < end; now += 1000000) {
        matrix_row_t before[ARRAY_SIZE(rows)];
        memcpy(before, matrix, sizeof(matrix));
        if (matrix_scan_custom(matrix) != !!memcmp(before, matrix, sizeof(matrix))) stop("it doesn't say whether a key has changed");
        encoder_driver_task();
        module_goes_on();
    }
}

// QMK's `protocol_pre_task` stays in a loop then, and only looks whether a key is pressed
static void suspend(int ms) {
    for (; ms > 0; ms -= 17, now += 17000000) {
        matrix_power_up();
        matrix_scan_custom(matrix);
        matrix_power_down();
    }
}

int main(int count, char **arguments) {
    if (count != 3) return 2;
    on_lhs = strcmp(arguments[1], "rhs");
    module_in(arguments[2]);
    matrix_init_custom();
    char what[16];
    for (int a, b; scanf("%15s", what) == 1;) {
        if (!strcmp(what, "key") && scanf("%d %d", &a, &b) == 2) down[a][b] = !down[a][b];
        else if (!strcmp(what, "press") && scanf("%d", &a)) module_presses(a, true);
        else if (!strcmp(what, "release") && scanf("%d", &a)) module_presses(a, false);
        else if (!strcmp(what, "turn") && scanf("%d", &a)) module_turns(a);
        else if (!strcmp(what, "layer") && scanf("%d", &a)) layer_state = 1 << a;
        else if (!strcmp(what, "caps") && scanf("%d", &a)) caps = a;
        else if (!strcmp(what, "quiet") && scanf("%u", &quiet)) continue;
        else if (!strcmp(what, "master") && scanf("%d", &master)) continue;
        else if (!strcmp(what, "off") && scanf("%d", &a)) printf("%d\n", (int)layer_state_set_kb(a));
        else if (!strcmp(what, "room") && scanf("%d", &room)) continue;
        else if (!strcmp(what, "run") && scanf("%d", &a)) run(a);
        else if (!strcmp(what, "suspend") && scanf("%d", &a)) suspend(a);
        else if (!strcmp(what, "screen")) module_says_screen();
        else if (!strcmp(what, "matrix")) for (size_t i = 0; i < ARRAY_SIZE(rows); i++) printf("%d%c", matrix[i], i + 1 < ARRAY_SIZE(rows) ? ' ' : '\n');
        else if (!strcmp(what, "clicks") || !strcmp(what, "which")) {
            printf("%d", waiting);
            for (int i = 0; i < waiting; i++) {
                if (what[0] == 'w') printf(" %d", clicks[i].which);
                printf(" %d", clicks[i].clockwise);
            }
            puts("");
            waiting = 0;
        } else if (!module_does(what)) stop(what);
    }
}

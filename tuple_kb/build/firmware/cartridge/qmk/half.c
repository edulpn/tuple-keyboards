// The keys of a half and of the cartridge in it, as one key matrix for QMK, whose first columns are the half's own.
//
// The rows are driven low, one at a time, and the columns are held high by pull-ups, so a column of a cartridge is never driven.
#include "encoder.h"
#include "../core/cartridge.h"
#include "../core/knobs.h"
#include "qmk.h"

#define SETTLE_US 10                        // for the pull-ups, after a row has let go of a column
#define LOOK_MS 100                         // between two looks for a cartridge

static const pin_t rows[] = MATRIX_ROW_PINS, columns[] = MATRIX_COL_PINS;

_Static_assert(ARRAY_SIZE(columns) + MAX_COLUMNS == MATRIX_COLS, "the cartridge's columns come after the half's own");

void matrix_init_custom(void) {
    for (uint8_t i = 0; i < ARRAY_SIZE(columns); i++) gpio_set_pin_input_high(columns[i]);
    for (uint8_t i = 0; i < ARRAY_SIZE(rows); i++) {
        gpio_write_pin_high(rows[i]);
        gpio_set_pin_output(rows[i]);
    }
    cartridge_look_every(LOOK_MS);
    cartridge_init(!is_keyboard_left());
}

static matrix_row_t read_columns(void) {
    matrix_row_t pressed = cartridge_columns() << ARRAY_SIZE(columns);
    for (uint8_t i = 0; i < ARRAY_SIZE(columns); i++) pressed |= !gpio_read_pin(columns[i]) << i;
    return pressed;
}

static matrix_row_t read_row(uint8_t row) {
    gpio_write_pin_low(rows[row]);
    wait_us(SETTLE_US);
    matrix_row_t pressed = read_columns();
    gpio_write_pin_high(rows[row]);
    wait_us(SETTLE_US);
    return pressed;
}

bool matrix_scan_custom(matrix_row_t matrix[]) {
    bool changed = false;
    for (uint8_t row = 0; row < ARRAY_SIZE(rows); row++) {
        matrix_row_t pressed = read_row(row);
        changed |= pressed != matrix[row];
        matrix[row] = pressed;
    }
    return changed;
}

void encoder_driver_init(void) {}

// QMK's queue is short: what it has no room for waits here.
void encoder_driver_task(void) {
    static int8_t detents[MAX_KNOBS];
    uint8_t first = is_keyboard_left() ? 0 : MAX_KNOBS;
    for (uint8_t i = 0; i < MAX_KNOBS; i++) {
        detents[i] += knobs_take(i);
        while (detents[i] && encoder_queue_event(first + i, detents[i] > 0)) detents[i] += detents[i] > 0 ? -1 : 1;
    }
}

// The keys of a half and of the module in it, as one key matrix for QMK, whose first columns are the half's own. The module's come after
// them, one below the other. The knob and the screen are here too.
#include "../core/bay.h"
#include "../core/pointer.h"
#include "../core/screen.h"
#include "encoder.h"
#include "quantum.h"

#define SETTLE_US 10                        // for the pull-ups, after a row has let go of a column
#define SCREEN_MS 60000                     // that it stays on after the last key

static const pin_t rows[] = HALF_ROWS, columns[] = HALF_COLUMNS;

#define ROWS ARRAY_SIZE(rows)

_Static_assert(ROWS * (MATRIX_COLS - ARRAY_SIZE(columns)) >= MODULE_KEYS, "every module's keys have a place");

// The rows rest high and the columns are held high by pull-ups. A row that is driven low takes the columns of its pressed keys with it.
void matrix_init_custom(void) {
    for (uint8_t i = 0; i < ARRAY_SIZE(columns); i++) gpio_set_pin_input_high(columns[i]);
    for (uint8_t i = 0; i < ROWS; i++) {
        gpio_write_pin_high(rows[i]);
        gpio_set_pin_output(rows[i]);
    }
    bay_start(!is_keyboard_left());
}

static matrix_row_t read_row(uint8_t row) {
    matrix_row_t pressed = 0;
    gpio_write_pin_low(rows[row]);
    wait_us(SETTLE_US);
    for (uint8_t i = 0; i < ARRAY_SIZE(columns); i++) pressed |= (matrix_row_t)!gpio_read_pin(columns[i]) << i;
    gpio_write_pin_high(rows[row]);
    wait_us(SETTLE_US);
    return pressed;
}

static matrix_row_t on_module(uint8_t row) {
    matrix_row_t pressed = 0;
    for (uint8_t key = row, column = ARRAY_SIZE(columns); key < MODULE_KEYS; key += ROWS, column++)
        pressed |= (matrix_row_t)(bay_keys() >> key & 1) << column;
    return pressed;
}

// Here and not in QMK's housekeeping, as only the keys are looked at while the computer sleeps, and these can wake it as well. Both halves
// know the layer, and when a key was last pressed on either.
static void look_after_module(void) {
    screen_show(get_highest_layer(layer_state | default_layer_state), host_keyboard_led_state().caps_lock);
    screen_light(last_input_activity_elapsed() < SCREEN_MS);
    bay_task();
}

bool matrix_scan_custom(matrix_row_t matrix[]) {
    look_after_module();
    bool changed = false;
    for (uint8_t row = 0; row < ROWS; row++) {
        matrix_row_t pressed = read_row(row) | on_module(row);
        changed |= pressed != matrix[row];
        matrix[row] = pressed;
    }
    return changed;
}

void encoder_driver_init(void) {}

// QMK's queue is short: what it has no room for waits here.
void encoder_driver_task(void) {
    static int8_t clicks;
    clicks += bay_turned();
    while (clicks && encoder_queue_event(is_keyboard_left() ? 0 : 1, clicks > 0)) clicks += clicks > 0 ? -1 : 1;
}

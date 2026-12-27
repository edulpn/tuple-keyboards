// A module bay for a simulated half: cartridges come and go, their keys and knobs join pins of the simulated chip, and their memory chip and
// sensor are on its I2C bus. In the rhs, a computer on the serial port also writes a chip. What happens when is in the tables below, in
// milliseconds since the start, and run.py knows what it should lead to.
#include <stdio.h>
#include <string.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/drivers/uart.h>
#include <zephyr/kernel.h>
#include "cartridges.h"

#define HALF DT_INST(0, tuple_half)
#define ON_RHS DT_PROP(HALF, turned)
#define CHIP 0x50
#define SENSOR 0x63
#define PAGE 32

// The simulated chip's own functions, for tests: NRF_GPIO.h of nrf_hw_models
void nrf_gpio_test_register_out_callback(void (*callback)(unsigned int port, unsigned int pin, bool high));
void nrf_gpio_test_change_pin_level(unsigned int port, unsigned int pin, bool high);
bool nrf_gpio_get_pin_level(unsigned int port, unsigned int pin);

typedef struct {
    uint8_t port, pin;
} place_t;

#define PLACE(node, property, i) {DT_PROP(DT_GPIO_CTLR_BY_IDX(node, property, i), port), DT_GPIO_PIN_BY_IDX(node, property, i)}

static const place_t rows[] = {DT_FOREACH_PROP_ELEM_SEP(HALF, row_gpios, PLACE, (, ))};
static const place_t columns[] = {DT_FOREACH_PROP_ELEM_SEP(HALF, col_gpios, PLACE, (, )),
                                  DT_FOREACH_PROP_ELEM_SEP(HALF, line_gpios, PLACE, (, ))};       // the cartridge's lines among them

enum { GPIO1 = DT_PROP_LEN(HALF, col_gpios), GPIO2, SCLK, MOSI, MISO, CS };

typedef enum { PLUG_PAD, PLUG_SENSOR, PLUG_BLANK, WRITE_PAD, ASK, UNPLUG, PRESS, RELEASE, CLOSE, OPEN, MOVE } what_t;

typedef struct {
    uint32_t at;
    what_t what;
    int8_t one, two;                    // a column and a row; a line; how far
} step_t;

// Taps are away from the half's looks at the bay, two a second on the half second: a key has to wake the half by itself
#define TAP(at, column, row) {at, PRESS, column, row}, {at + 100, RELEASE, column, row}
#define DETENT(at, first, second) {at, CLOSE, first}, {at + 10, CLOSE, second}, {at + 20, OPEN, first}, {at + 30, OPEN, second}

static const step_t steps[] = {
#if ON_RHS
    {23000, PLUG_PAD},
    TAP(27100, CS, 3),                  // turned, its last key is the first one
    DETENT(28000, MOSI, MISO),
    {29000, PRESS, CS, 3},
    {29500, UNPLUG},
    {31000, PLUG_SENSOR},
    {33000, MOVE, 10, -4},
    {34000, UNPLUG},
    {35000, PLUG_BLANK},
    {36000, WRITE_PAD},                 // a line at a time, which takes less than a second
    {38000, ASK},
    TAP(39100, CS, 3),
#else
    {12000, PLUG_PAD},
    TAP(13100, 0, 0),                   // the half's own
    TAP(14100, GPIO1, 0),
    DETENT(14500, MOSI, MISO),
    DETENT(14800, MISO, MOSI),
    TAP(15100, 1, 4),                   // the push button
    {15500, PRESS, CS, 3},              // holds fn
    TAP(15700, GPIO1, 0),
    {16000, RELEASE, CS, 3},
    TAP(16150, CS, 1),
    {16500, PRESS, GPIO2, 0},
    {17000, UNPLUG},
    {19000, PLUG_SENSOR},
    {21000, MOVE, 10, -4},
    {22000, UNPLUG},
#endif
};

static uint8_t chip[1024];
static bool plugged, has_sensor;
static uint8_t pressed[ARRAY_SIZE(columns)];                        // a bit for each row
static bool closed[ARRAY_SIZE(columns)];
static int8_t moved[2];

// ---- the pins

static bool is_low(size_t column) {
    if (closed[column]) return true;
    for (size_t row = 0; row < ARRAY_SIZE(rows); row++)
        if (pressed[column] & BIT(row) && !nrf_gpio_get_pin_level(rows[row].port, rows[row].pin)) return true;
    return false;
}

// Everything that nothing holds low is high: the chip's own pull-ups aren't simulated.
static void join(void) {
    for (size_t i = 0; i < ARRAY_SIZE(columns); i++) nrf_gpio_test_change_pin_level(columns[i].port, columns[i].pin, !is_low(i));
}

static void row_changed(unsigned int port, unsigned int pin, bool high) {
    for (size_t row = 0; row < ARRAY_SIZE(rows); row++)
        if (rows[row].port == port && rows[row].pin == pin) join();
}

// ---- the bus

// The first two bytes to the chip say where. More are written there.
static void ask_chip(const uint8_t *bytes, size_t size, struct i2c_msg *answer) {
    size_t at = (bytes[0] << 8 | bytes[1]) % sizeof(chip);
    memcpy(chip + at, bytes + 2, MIN(size - 2, sizeof(chip) - at));
    if (answer) memcpy(answer->buf, chip + at, MIN(answer->len, sizeof(chip) - at));
}

// It is read from its only registers, and has its settings thrown away.
static void ask_sensor(struct i2c_msg *answer) {
    if (!answer) return;
    memcpy(answer->buf, moved, MIN(answer->len, sizeof(moved)));
    memset(moved, 0, sizeof(moved));
}

static int transfer(const struct device *device, struct i2c_msg *messages, uint8_t count, uint16_t address) {
    struct i2c_msg *answer = count > 1 ? &messages[1] : NULL;
    if (plugged && address == CHIP) ask_chip(messages[0].buf, messages[0].len, answer);
    else if (plugged && has_sensor && address == SENSOR) ask_sensor(answer);
    else return -EIO;
    return 0;
}

static int configure(const struct device *device, uint32_t settings) {
    return 0;
}

static DEVICE_API(i2c, bus_api) = {.configure = configure, .transfer = transfer};

DEVICE_DT_DEFINE(DT_NODELABEL(i2c0), NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_I2C_INIT_PRIORITY, &bus_api);

// ---- the serial port, in the place of USB

static uart_irq_callback_user_data_t heard;
static void *heard_with;
static const char *saying = "";

static void set_heard(const struct device *port, uart_irq_callback_user_data_t callback, void *user_data) {
    heard = callback;
    heard_with = user_data;
}

static void nothing(const struct device *port) {}

static int always(const struct device *port) {
    return 1;
}

static int is_saying(const struct device *port) {
    return *saying != 0;
}

static int hear(const struct device *port, uint8_t *into, int size) {
    int count = 0;
    while (count < size && *saying) into[count++] = *saying++;
    return count;
}

// The half's answers go into the log, a line at a time.
static void answered(const struct device *port, unsigned char character) {
    static char line[100];
    static size_t used;
    if (character != '\n' && used < sizeof(line) - 1) {
        line[used++] = character;
        return;
    }
    line[used] = 0;
    used = 0;
    printk("answer: %s\n", line);
}

static DEVICE_API(uart, port_api) = {
    .poll_out = answered, .fifo_read = hear, .irq_rx_enable = nothing, .irq_rx_ready = is_saying, .irq_update = always,
    .irq_callback_set = set_heard,
};

DEVICE_DT_DEFINE(DT_CHOSEN(tuple_cartridge_serial), NULL, NULL, NULL, NULL, POST_KERNEL, CONFIG_SERIAL_INIT_PRIORITY, &port_api);

static void say(const char *line) {
    saying = line;
    heard(DEVICE_DT_GET(DT_CHOSEN(tuple_cartridge_serial)), heard_with);
    k_sleep(K_MSEC(50));
}

// From the last page to the first, as tuple_kb/cartridge.py does.
static void write_chip(const uint8_t *data, size_t size) {
    for (int at = (size - 1) / PAGE * PAGE; at >= 0; at -= PAGE) {
        char line[80];
        int end = snprintf(line, sizeof(line), "w %04x ", at);
        for (size_t i = at; i < MIN(at + PAGE, size); i++) end += snprintf(line + end, sizeof(line) - end, "%02x", data[i]);
        snprintf(line + end, sizeof(line) - end, "\n");
        say(line);
    }
}

// ---- what happens

static void plug(const uint8_t *holds, size_t size) {
    memset(chip, 0xFF, sizeof(chip));
    memcpy(chip, holds, size);
    has_sensor = holds == sensor;
    plugged = true;
}

static void unplug(void) {
    plugged = false;
    memset(pressed, 0, sizeof(pressed));
    memset(closed, 0, sizeof(closed));
}

static void act(const step_t *step) {
    switch (step->what) {
    case PLUG_PAD: plug(pad, sizeof(pad)); break;
    case PLUG_SENSOR: plug(sensor, sizeof(sensor)); break;
    case PLUG_BLANK: plug(chip, 0); break;
    case WRITE_PAD: write_chip(pad, sizeof(pad)); break;
    case ASK: say("?\n"); break;
    case UNPLUG: unplug(); break;
    case PRESS: pressed[step->one] |= BIT(step->two); break;
    case RELEASE: pressed[step->one] &= ~BIT(step->two); break;
    case CLOSE: closed[step->one] = true; break;
    case OPEN: closed[step->one] = false; break;
    case MOVE:
        moved[0] = step->one;
        moved[1] = step->two;
    }
    join();
}

static void play(void) {
    nrf_gpio_test_register_out_callback(row_changed);
    join();
    for (size_t i = 0; i < ARRAY_SIZE(steps); i++) {
        k_sleep(K_TIMEOUT_ABS_MS(steps[i].at));
        act(&steps[i]);
    }
}

K_THREAD_DEFINE(player, 1024, play, NULL, NULL, NULL, 0, 0, 0);

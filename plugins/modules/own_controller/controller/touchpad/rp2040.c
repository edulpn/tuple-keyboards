// See rp2040.h.
#include "rp2040.h"
#include "hardware/gpio.h"
#include "pico/i2c_slave.h"
#include "tuple_module.h"

static uint8_t news_pin;
static uint8_t written[OWN_TOLD_LENGTH + 1], count;     // one more than it has to be, to see one that is too long
static bool reads;

static void on_i2c(i2c_inst_t *i2c, i2c_slave_event_t event) {
    if (event == I2C_SLAVE_RECEIVE) {
        uint8_t byte = i2c_read_byte_raw(i2c);
        if (count < sizeof(written)) written[count++] = byte;
    } else if (event == I2C_SLAVE_REQUEST) {
        if (!reads) tuple_begins();
        reads = true;
        i2c_write_byte_raw(i2c, tuple_next());
    } else {
        if (!reads) tuple_told(written, count);
        reads = false;
        count = 0;
        rp2040_calls();
    }
}

void rp2040_calls(void) {                   // pulls it low or lets go of it, and never drives it high
    gpio_set_dir(news_pin, tuple_has_news());
}

void rp2040_joins(i2c_inst_t *i2c, uint8_t sda, uint8_t scl, uint8_t news) {
    news_pin = news;
    gpio_init(news);                        // an input, that would be low as an output
    i2c_init(i2c, 400000);
    gpio_set_function(sda, GPIO_FUNC_I2C);
    gpio_set_function(scl, GPIO_FUNC_I2C);
    i2c_slave_init(i2c, OWN_ADDRESS, on_i2c);
}

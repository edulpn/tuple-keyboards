// Waveshare's RP2040-Touch-LCD-1.28 as a small touchpad: it moves the pointer, and a tap is a click. Its picture stays dark: what it could
// show is in tuple_layer() and its neighbours. Compiled, but not tried on a real one yet.
#include <stdlib.h>
#include "pico/stdlib.h"
#include "rp2040.h"
#include "tuple_module.h"

// To the keyboard, on the 12-pin connector
#define SDA 16
#define SCL 17
#define NEWS 18

// Its touch chip, a CST816S
#define TOUCH_SDA 6
#define TOUCH_SCL 7
#define TOUCH_LINES (1 << 21 | 1 << 22)     // the chip's reset and its call, both of which want to be high
#define TOUCH 0x15
#define FINGERS 0x02                        // how many, then x and y, two bytes each, the higher one first
#define STAYS_AWAKE 0xFE

#define LOOK_MS 8
#define SPEED 3                             // counts for each of its 240 points, which are 0.14 mm. The keyboard's own keys change it further
#define TAP_MS 200                          // a touch that is shorter
#define TAP_POINTS 6                        // and moves less is a tap
#define CLICK_MS 30                         // long enough for the keyboard to see it go down and up

typedef struct {
    bool down;
    int16_t x, y;
} touch_t;

static bool look(touch_t *touch) {
    const uint8_t from = FINGERS;
    uint8_t said[5];
    if (i2c_write_timeout_us(i2c1, TOUCH, &from, 1, true, 1000) != 1) return false;
    if (i2c_read_timeout_us(i2c1, TOUCH, said, sizeof(said), false, 1000) != sizeof(said)) return false;
    touch->down = said[0] != 0;
    touch->x = (said[1] & 0x0F) << 8 | said[2];
    touch->y = (said[3] & 0x0F) << 8 | said[4];
    return true;
}

static void start_touch(void) {
    gpio_init_mask(TOUCH_LINES);
    gpio_pull_up(21);
    gpio_pull_up(22);
    i2c_init(i2c1, 400000);
    gpio_set_function(TOUCH_SDA, GPIO_FUNC_I2C);
    gpio_set_function(TOUCH_SCL, GPIO_FUNC_I2C);
    gpio_pull_up(TOUCH_SDA);
    gpio_pull_up(TOUCH_SCL);
}

// As the user sees it: the right half has it turned by half a turn
static void moves(int16_t x, int16_t y) {
    int16_t way = tuple_turned() ? -SPEED : SPEED;
    if (x || y) tuple_moves(x * way, y * way);
}

int main(void) {
    rp2040_joins(i2c0, SDA, SCL, NEWS);
    start_touch();

    touch_t last = {0};
    uint32_t since = 0, clicked = 0;
    int far = 0;
    bool clicks = false, awake = false;
    while (true) {
        uint32_t now = to_ms_since_boot(get_absolute_time());
        touch_t touch = last;
        // it doesn't answer while it sleeps, until somebody touches it
        if (!look(&touch)) touch.down = awake = false;
        else if (!awake) awake = i2c_write_timeout_us(i2c1, TOUCH, (const uint8_t[]){STAYS_AWAKE, 1}, 2, false, 1000) == 2;

        if (touch.down && last.down) {
            int16_t x = touch.x - last.x, y = touch.y - last.y;
            far += abs(x) + abs(y);
            moves(x, y);
        } else if (touch.down) {
            since = now;
            far = 0;
        } else if (last.down && now - since < TAP_MS && far < TAP_POINTS) {
            tuple_button(0, clicks = true);
            clicked = now;
        }
        if (clicks && now - clicked >= CLICK_MS) tuple_button(0, clicks = false);
        last = touch;
        rp2040_calls();
        sleep_ms(LOOK_MS);
    }
}

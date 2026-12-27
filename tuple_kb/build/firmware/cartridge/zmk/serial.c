// The USB serial port that a cartridge's chip is written over: see ../core/serial.h.
#include "../core/serial.h"
#include <zephyr/device.h>
#include <zephyr/drivers/uart.h>
#include <zephyr/kernel.h>
#include "../core/port.h"

static const struct device *const port = DEVICE_DT_GET(DT_CHOSEN(tuple_cartridge_serial));

K_MSGQ_DEFINE(received, 1, 256, 1);

void port_say(const char *text) {
    while (*text) uart_poll_out(port, *text++);
}

static void take(struct k_work *work) {
    char character;
    while (!k_msgq_get(&received, &character, K_NO_WAIT)) serial_receive(character);
}

static K_WORK_DEFINE(take_work, take);

static void on_interrupt(const struct device *device, void *unused) {
    uint8_t character;
    while (uart_irq_update(device) && uart_irq_rx_ready(device) && uart_fifo_read(device, &character, 1) == 1)
        k_msgq_put(&received, &character, K_NO_WAIT);
    k_work_submit(&take_work);
}

static int init(void) {
    if (!device_is_ready(port)) return -ENODEV;
    uart_irq_callback_user_data_set(port, on_interrupt, NULL);
    uart_irq_rx_enable(port);
    return 0;
}

SYS_INIT(init, APPLICATION, CONFIG_APPLICATION_INIT_PRIORITY);

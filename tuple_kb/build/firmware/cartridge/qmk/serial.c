// The USB serial port that a cartridge's chip is written over: see ../core/serial.h.
#include "../core/serial.h"
#include "../core/port.h"
#include "virtser.h"

void port_say(const char *text) {
    while (*text) virtser_send(*text++);
}

void virtser_recv(const uint8_t character) {
    serial_receive(character);
}

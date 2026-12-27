// Writes a description into the chip of the cartridge in this half, and reads it back, over a USB serial port. Lines of text:
//   ?              which half this is and what is in it: "cartridge 1 lhs running 212 9f3a Number pad"
//   r 0040 20      reads that many bytes from there on, both in hexadecimal: "0040 54430100..."
//   w 0040 5443..  writes them, all within one page of 32 bytes: "ok"
// Anything it can't do is answered with "error" and why. tuple_kb/cartridge.py is the other end.
#pragma once

void serial_receive(char character);

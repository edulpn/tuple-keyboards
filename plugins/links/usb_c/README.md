# A USB-C cable: 5 V, ground, TX and RX

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › A USB-C cable: 5 V, ground, TX and RX

The link of the wired builds, with QMK. One half goes on USB and powers the other through this cable.

- **Cable:** any USB-C to USB-C cable with data lines, up to 2 m. It carries a serial link between the halves, not USB.
- **Parts per half:** a through-hole USB-C jack ([GCT USB4085](https://gct.co/connector/usb4085)), a resistor, a capacitor and a surge diode for each data line, and a resettable fuse.
- **Two USB-C ports on each half:** the computer goes on the controller's. On the link jack alone no key does anything, and [nothing is damaged](../../../docs/power-and-link.md#why-usb-c).
- **Only one half goes on USB.** With both plugged in, the cable joins two USB supplies. A charger or a computer in the link jack does the same while the keyboard is on USB.
- **Which half is which:** the RHS [solder jumper](../../../docs/half-board.md#solder-jumpers) is closed on the right half.
- [How the link works](../../../docs/power-and-link.md#link-between-the-halves), and why it can be plugged in while powered.

# Modules

[Home](../README.md) › Docs › [Platform design](design.md) › Modules

A module is anything that goes in a half's bay: a knob, a trackpad, a pointing stick, a screen. Each is a [plugin](code.md#the-plugin-interface) with its own small board and cover plate.

## Connector

The connector is [VIK](https://github.com/sadekbaroudi/vik): 12-pin, 0.5 mm pitch FPC, 3.3 V logic, with I2C, SPI, two GPIOs, LED data, 3.3 V, 5 V and ground. Existing VIK modules plug in, but need a carrier made for the bay: VIK's own large mounting pattern doesn't fit Tuple58's. Tuple's modules plug into other VIK keyboards too, apart from the knob's push button, which has its own header.

- **One connector per half**, with a copy on each face of the board. Each copy has VIK's pin order as seen from its own face, so both halves take a standard VIK cable (12-pin, contacts on the same side at both ends, "Type A").
- **5 V is present on wired builds only** (see [5 V](power-and-link.md#5-v)). A module that needs it is refused in a wireless build.
- **LED data** comes from the end of the half's LED chain. When the LEDs are left off, the [LED bypass](half-board.md#solder-jumpers) passes the data straight through. A wireless build has no LED data, and a module that needs it is refused.
- **I2C pull-ups** are on the module, as VIK asks.
- A half without a module needs no connector.

## Bays

A bay is the space a module goes in: a place on the half board, a volume in the case, screw positions and an opening in the top.

- Because the board is reversible, both halves have the same bays, and modules can swap sides.
- A module brings its own carrier and cover plate. The bay's screw positions and opening don't change once a keyboard is released.
- An empty bay takes a blank cover.
- Where a keyboard has its bays, and how large they are, is on its own page ([Tuple58](../keyboards/tuple58/README.md#the-bay)).

## First modules

| module | signals | notes |
|---|---|---|
| trackpad | I2C, GPIO 1 = RDY, GPIO 2 = reset | Azoteq TPS43 on an adapter board of our own. The [existing VIK adapter](https://github.com/sadekbaroudi/vik/tree/master/pcb/azoteq-tps) for it leaves both GPIOs unused, and the [ZMK driver](https://github.com/AYM1607/zmk-driver-azoteq-iqs5xx) needs RDY. |
| knob | GPIO 1 and 2 = A and B | the push button is a key in the [matrix](half-board.md#matrix). It takes a 2-pin through-hole header beside the connector, because VIK carries no matrix lines and the knob's A and B use both its GPIOs; its diode is on the half board |

**The TPS43 is discontinued.** Azoteq's [end-of-life notice](https://www.azoteq.com/wp-content/uploads/2026/10/EOL_Notice_October_2026.pdf) lists it as closed since April 2024, and what is left is reseller stock. The bay and the signals are therefore not tied to it. The planned second trackpad is the open-source [IQS7211E 40 mm module](https://github.com/sekigon-gonnoc/iqs7211e-trackpad-module), which uses the same kind of signals and has a [ZMK driver](https://github.com/sekigon-gonnoc/zmk-driver-iqs7211e). That driver is GPL-3.0, so firmware released with it has to follow that licence.

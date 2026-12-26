# Modules

[Home](../README.md) › Docs › [Platform design](design.md) › Modules

A module is anything that goes in a half's bay: a knob, a trackpad, a trackball, a pointing stick, a screen. Each is a [plugin](code.md#the-plugin-interface) with its own small board, and it shapes the [lid](case.md) over its bay.

## Connector

The connector is [VIK](https://github.com/sadekbaroudi/vik), and our boards [keep to its rules](vik.md): 12-pin, 0.5 mm pitch FPC, 3.3 V logic, with I2C, SPI, two GPIOs, LED data, 3.3 V, 5 V and ground. Existing VIK modules plug in, but need a carrier made for the bay: VIK's own large mounting pattern doesn't fit Tuple58's. Tuple's modules plug into other VIK keyboards too, apart from the knob's push button, which has its own header.

- **One connector per half**, with a copy on each face of the board. Each copy has VIK's pin order as seen from its own face, so both halves take a standard VIK cable (12-pin, contacts on the same side at both ends, "Type A"). On Tuple58 it is 60 mm long: about 50 mm would reach, and the rest is for plugging it in with the lid open.
- **It sits on the bay's middle line**, and so does the connector on a module's own board. On the rhs the half board is turned over, so its connector's mouth is on the other side: a module goes in turned by half a turn there. Only on the middle line are the two connectors then still in line with each other, which a flat cable needs. The [board check](checks.md#the-modules-boards) compares them.
- **5 V is present on wired builds only** (see [5 V](power-and-link.md#5-v)). A module that needs it is refused in a wireless build.
- **LED data** comes from the end of the half's LED chain. When the LEDs are left off, the [LED bypass](half-board.md#solder-jumpers) passes the data straight through. A wireless build has no LED data, and a module that needs it is refused.
- **I2C pull-ups** are on the module, as VIK asks.
- A half without a module needs no connector.

## Bays

A bay is the space a module goes in: a place on the half board, a volume in the case, screw positions and an opening in the top.

- Because the board is reversible, both halves have the same bays, and modules can swap sides.
- A module brings its own [board](#a-modules-own-board) and says what its [lid](case.md) needs: openings, screw posts, a pocket. The lid's outline and screws don't change once a keyboard is released.
- An empty bay takes a plain lid.
- A keyboard can leave its half board open under the bay, for a module that is deeper than the room above it, as the trackball is. The cable then goes down through the opening.
- Which modules go in is part of a [build](code.md#the-design-model), as they need their own firmware. The half board is the same for all of them.
- Where a keyboard has its bays, and how large they are, is on its own page ([Tuple58](../keyboards/tuple58/README.md#the-bay)).

## A module's own board

A module's [plugin](plugins.md) describes its board as data, with the same parts and wires as the half board: outline, parts, hand-laid copper, prints. The platform pours the ground, [checks it](checks.md#the-modules-boards) and writes its order files. Everything on it can be soldered by hand; the finest part is the cable connector, as on the half board.

| | above | below |
|---|---|---|
| [knob](../plugins/modules/knob_ec11/README.md), 32.3 × 21.6 mm | ![](../plugins/modules/knob_ec11/images/above.png) | ![](../plugins/modules/knob_ec11/images/below.png) |
| [trackpad adapter](../plugins/modules/trackpad_tps43/README.md), 14 × 23 mm | ![](../plugins/modules/trackpad_tps43/images/above.png) | ![](../plugins/modules/trackpad_tps43/images/below.png) |
| [trackball's sensor](../plugins/modules/trackball_34/README.md), 25.6 × 24.8 mm | ![](../plugins/modules/trackball_34/images/above.png) | ![](../plugins/modules/trackball_34/images/below.png) |

## First modules

| module | signals | notes |
|---|---|---|
| [trackpad](../plugins/modules/trackpad_tps43/README.md) | I2C, GPIO 1 = RDY, GPIO 2 = reset | Azoteq TPS43 on an adapter board of our own. The [existing VIK adapter](https://github.com/sadekbaroudi/vik/tree/master/pcb/azoteq-tps) for it leaves both GPIOs unused, and the [ZMK driver](https://github.com/AYM1607/zmk-driver-azoteq-iqs5xx) needs RDY. |
| [trackball](../plugins/modules/trackball_34/README.md) | SPI, GPIO 1 = moved, GPIO 2 = reset | a 34 mm ball in a printed cup, with a PMW3610 sensor on a board of our own |
| [knob](../plugins/modules/knob_ec11/README.md) | GPIO 1 and 2 = A and B | the push button is a key in the [matrix](half-board.md#matrix). It takes two wires, soldered into a pair of holes beside the connector, because VIK carries no matrix lines and the knob's A and B use both its GPIOs; its diode is on the half board |

**The TPS43 is discontinued.** Azoteq's [end-of-life notice](https://www.azoteq.com/wp-content/uploads/2026/10/EOL_Notice_October_2026.pdf) lists it as closed since April 2024, and what is left is reseller stock. The bay and the signals are therefore not tied to it. The planned second trackpad is the open-source [IQS7211E 40 mm module](https://github.com/sekigon-gonnoc/iqs7211e-trackpad-module), which uses the same kind of signals and has a [ZMK driver](https://github.com/sekigon-gonnoc/zmk-driver-iqs7211e). That driver is GPL-3.0, so firmware released with it has to follow that licence.

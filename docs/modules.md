# Modules

[Home](../README.md) › Docs › [Platform design](design.md) › Modules

A module is anything that goes in a half's bay: a knob, a trackpad, a trackball, a few keys, a pointing stick, a screen. Each is a [plugin](code.md#the-plugin-interface) with its own small board, and it shapes the [lid](case.md) over its bay.

## Connector

A half and its module are joined by the [module port](port.md): a 22-contact flat cable with I2C, SPI, two GPIOs, the matrix rows, data for lights, 3.3 V and the controller's RAW supply. Its page has the contacts, the rules and what a module can do with them.

- **One connector per half**, with a copy on each face of the board. Each copy has the same order as seen from its own face, so both halves take the same cable.
- **It sits on the bay's middle line**, and so does the connector on a module's own board. On the rhs the half board is turned over, so its connector's mouth is on the other side: a module goes in turned by half a turn there. Only on the middle line are the two connectors then still in line with each other, which a flat cable needs. The [board check](checks.md#the-modules-boards) compares them.
- A half without a module needs no connector.

## Bays

A bay is the space a module goes in: a place on the half board, a volume in the case, screw positions and an opening in the top.

- Because the board is reversible, both halves have the same bays, and modules can swap sides.
- A module brings its own [board](#a-modules-own-board) and says what its [lid](case.md) needs: openings, screw posts, a pocket. The lid's outline and screws don't change once a keyboard is released.
- An empty bay takes a plain lid.
- A keyboard can leave its half board open under the bay, for a module that is deeper than the room above it, as the trackball is. The cable then goes down through the opening.
- Which modules go in is part of a [build](code.md#the-design-model), as they need their own firmware. Any module goes on either half: [two options](code.md#commands) say which. The half board is the same for all of them.
- Where a keyboard has its bays, and how large they are, is on its own page ([Tuple58](../keyboards/tuple58/README.md#the-bay)).

## A module's own board

A module's [plugin](plugins.md) describes its board as data, with the same parts and wires as the half board: outline, parts, hand-laid copper, prints. The platform pours the ground, [checks it](checks.md#the-modules-boards) and writes its order files. Everything on it can be soldered by hand; the finest part is the cable connector, as on the half board.

| | above | below |
|---|---|---|
| [knob](../plugins/modules/knob_ec11/README.md), 32.3 × 27 mm | ![](../plugins/modules/knob_ec11/images/above.png) | ![](../plugins/modules/knob_ec11/images/below.png) |
| [trackpad adapter](../plugins/modules/trackpad_tps43/README.md), 19.2 × 25.6 mm | ![](../plugins/modules/trackpad_tps43/images/above.png) | ![](../plugins/modules/trackpad_tps43/images/below.png) |
| [trackball's sensor](../plugins/modules/trackball_34/README.md), 25.6 × 25.9 mm | ![](../plugins/modules/trackball_34/images/above.png) | ![](../plugins/modules/trackball_34/images/below.png) |
| [knob and screen](../plugins/modules/knob_oled/README.md), 38 × 37 mm | ![](../plugins/modules/knob_oled/images/above.png) | ![](../plugins/modules/knob_oled/images/below.png) |
| [four keys](../plugins/modules/keys_choc4/README.md), 40 × 36.4 mm | ![](../plugins/modules/keys_choc4/images/above.png) | ![](../plugins/modules/keys_choc4/images/below.png) |

## First modules

| module | signals | notes |
|---|---|---|
| [trackpad](../plugins/modules/trackpad_tps43/README.md) | I2C, GPIO 1 = RDY, GPIO 2 = reset | Azoteq TPS43 on an adapter board of our own |
| [trackball](../plugins/modules/trackball_34/README.md) | SPI, GPIO 1 = moved, GPIO 2 = reset | a 34 mm ball in a printed cup, with a PMW3610 sensor on a board of our own |
| [knob](../plugins/modules/knob_ec11/README.md) | GPIO 1 and 2 = A and B, COL1 and ROW4 = the push button | the button is a key in the [matrix](half-board.md#matrix) with its diode on the knob's board |
| [knob and screen](../plugins/modules/knob_oled/README.md) | the knob's, and I2C | a 0.91 inch OLED in front of the knob, for the left half |
| [four keys](../plugins/modules/keys_choc4/README.md) | MOSI and SCLK as columns, ROW0 and ROW1 | low-profile switches in hotswap sockets, level with the keyboard's own keys |

How the first two move the pointer, and the keys that set their speed, are on the page for [pointing modules](pointing.md).

**The TPS43 is discontinued.** Azoteq's [end-of-life notice](https://www.azoteq.com/wp-content/uploads/2026/10/EOL_Notice_October_2026.pdf) lists it as closed since April 2024, and what is left is reseller stock. The bay and the signals are therefore not tied to it. The planned second trackpad is the open-source [IQS7211E 40 mm module](https://github.com/sekigon-gonnoc/iqs7211e-trackpad-module), which uses the same kind of signals.

# Modules

[Home](../README.md) › Docs › [Platform design](design.md) › Modules

A module is anything that goes in a half's bay: a knob, a trackpad, a trackball, a few keys, sliders, a screen, or something with a [controller of its own](own-controller.md). Each is a [plugin](code.md#the-plugin-interface) with its own small board, and it shapes the [lid](case.md) over its bay.

**Any of them goes on either half, and changing one takes no new firmware:** [unplug the keyboard, swap the module and its lid](daily-use.md#changing-a-module), and plug it in again. The one exception is the [touchscreen](../plugins/modules/own_controller/README.md), which needs a wired keyboard without RGB.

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
- A keyboard can leave its half board open under the bay, for a module that is deeper than the room above it, as the trackball, the dial and the toggle switches are. The cable then goes down through the opening.
- Which modules go in is part of a [build](code.md#the-design-model), for its parts list, its lids and its pictures. [Two options](code.md#commands) say which. The half board and the [firmware](firmware.md) are the same for all of them.
- Where a keyboard has its bays, and how large they are, is on its own page ([Tuple58](../keyboards/tuple58/README.md#the-bay)).

## How a half knows its module

The firmware has the code for every module on this page. When a half gets its power it finds out which one it has, and starts that one's. One with resistors is known in less than a thousandth of a second, one with a chip when that has started, within a second or two.

- **A knob, a key or a switch can't answer a question,** so the module's board says it with resistors: they hold MISO, the chip select, or both, with 1 kΩ. That is less than any pull-up in a controller, and more than enough to do no harm. Each of these modules has a resistor pattern of its own.
- **A chip on I2C can answer.** One pattern says "ask me", and which address answers says which module it is. So any number of them can share that pattern.
- **Without any resistors** it can be the trackball or the trackpad, whose sensors each have a number of their own. Both are asked in turn until one answers:

| MISO | chip select | module |
|---|---|---|
| open | open | [trackball](../plugins/modules/trackball_34/README.md), [trackpad](../plugins/modules/trackpad_tps43/README.md), or none |
| low | open | [knob](../plugins/modules/knob_ec11/README.md) |
| open | low | [knob and screen](../plugins/modules/knob_oled/README.md) |
| low | low | [four keys](../plugins/modules/keys_choc4/README.md) |
| high | low | [toggle switches](../plugins/modules/switches_4/README.md) |
| high | open | asked on I2C: [1.3 inch screen](../plugins/modules/screen_13/README.md) at 0x3C, [sliders](../plugins/modules/sliders_4/README.md) at 0x48, [scroll dial](../plugins/modules/dial_as5600/README.md) at 0x36, [own controller](../plugins/modules/own_controller/README.md) at 0x54 |

- **The chip select is never held high** to say something, as a sensor may do that by itself.
- **What a firmware doesn't know** is a newer module. It then starts nothing. If the resistors say "ask me", it goes on asking for the addresses it knows, at first ten times a second and later once a minute.
- **Only at the start.** A module is changed with the power off, as the lid's screws and the flat cable aren't made for more.

**A module that isn't on this page** needs no new firmware if it has a [controller of its own](own-controller.md) that says what it does. One with another chip needs a firmware with a driver for that, and an address on I2C that is still free: every pattern of resistors is taken. The resistors are in the plugin's board, named `strap-…`, and the [firmware's list](firmware.md#how-it-is-made) is written from them. The [firmware check](checks.md#the-firmware) sees to it that no two modules say the same.

## A module's own board

A module's [plugin](plugins.md) describes its board as data, with the same parts and wires as the half board: outline, parts, hand-laid copper, prints. The platform pours the ground, [checks it](checks.md#the-modules-boards) and writes its order files. Everything on it can be soldered by hand; the finest part is the cable connector, as on the half board, and the sliders' ADC is as fine.

| | above | below |
|---|---|---|
| [knob](../plugins/modules/knob_ec11/README.md), 32.3 × 27 mm | ![](../plugins/modules/knob_ec11/images/above.png) | ![](../plugins/modules/knob_ec11/images/below.png) |
| [trackpad adapter](../plugins/modules/trackpad_tps43/README.md), 19.2 × 25.6 mm | ![](../plugins/modules/trackpad_tps43/images/above.png) | ![](../plugins/modules/trackpad_tps43/images/below.png) |
| [trackball's sensor](../plugins/modules/trackball_34/README.md), 25.6 × 25.9 mm | ![](../plugins/modules/trackball_34/images/above.png) | ![](../plugins/modules/trackball_34/images/below.png) |
| [knob and screen](../plugins/modules/knob_oled/README.md), 38 × 37 mm | ![](../plugins/modules/knob_oled/images/above.png) | ![](../plugins/modules/knob_oled/images/below.png) |
| [four keys](../plugins/modules/keys_choc4/README.md), 40 × 36.4 mm | ![](../plugins/modules/keys_choc4/images/above.png) | ![](../plugins/modules/keys_choc4/images/below.png) |
| [sliders](../plugins/modules/sliders_4/README.md), 43.6 × 42.4 mm | ![](../plugins/modules/sliders_4/images/above.png) | ![](../plugins/modules/sliders_4/images/below.png) |
| [toggle switches](../plugins/modules/switches_4/README.md), 25.3 × 26.6 mm | ![](../plugins/modules/switches_4/images/above.png) | ![](../plugins/modules/switches_4/images/below.png) |
| [scroll dial](../plugins/modules/dial_as5600/README.md), 25.6 × 26.6 mm | ![](../plugins/modules/dial_as5600/images/above.png) | ![](../plugins/modules/dial_as5600/images/below.png) |
| [adapter for the 1.3 inch screen or an own controller](../plugins/modules/screen_13/README.md), 19.2 × 26.4 mm | ![](../plugins/modules/screen_13/images/above.png) | ![](../plugins/modules/screen_13/images/below.png) |

## The modules

| module | signals | notes |
|---|---|---|
| [trackpad](../plugins/modules/trackpad_tps43/README.md) | I2C, GPIO 1 = RDY, GPIO 2 = reset | Azoteq TPS43 on an adapter board of our own |
| [trackball](../plugins/modules/trackball_34/README.md) | SPI, GPIO 1 = moved, GPIO 2 = reset | a 34 mm ball in a printed cup, with a PMW3610 sensor on a board of our own |
| [knob](../plugins/modules/knob_ec11/README.md) | GPIO 1 and 2 = A and B, COL1 and ROW4 = the push button, MISO | the button is a key in the [matrix](half-board.md#matrix) with its diode on the knob's board |
| [knob and screen](../plugins/modules/knob_oled/README.md) | the knob's, I2C and the chip select instead of MISO | a 0.91 inch OLED in front of the knob, for the left half |
| [four keys](../plugins/modules/keys_choc4/README.md) | a line each: GPIO 1 and 2, SCLK, MOSI. MISO and the chip select | low-profile switches in hotswap sockets, level with the keyboard's own keys |
| [toggle switches](../plugins/modules/switches_4/README.md) | a line each, as the keys. MISO and the chip select | four that each keep a layer on |
| [sliders](../plugins/modules/sliders_4/README.md) | I2C, MISO | four with 15 mm of travel: volume, screen, the pointer's speeds |
| [scroll dial](../plugins/modules/dial_as5600/README.md) | I2C, MISO | a 38 mm dial on a ball bearing, with a magnet over an AS5600 |
| [1.3 inch screen](../plugins/modules/screen_13/README.md) | I2C, MISO | layer and caps lock, large |
| [own controller](../plugins/modules/own_controller/README.md) | I2C, GPIO 1 = news, RAW, MISO | a round touchscreen, for wired keyboards, as the example of [one that brings its own program](own-controller.md) |

How the first two move the pointer, and the keys that set their speed, are on the page for [pointing modules](pointing.md).

**The TPS43 is discontinued.** Azoteq's [end-of-life notice](https://www.azoteq.com/wp-content/uploads/2026/10/EOL_Notice_October_2026.pdf) lists it as closed since April 2024, and what is left is reseller stock. The bay and the signals are therefore not tied to it. The planned second trackpad is the open-source [IQS7211E 40 mm module](https://github.com/sekigon-gonnoc/iqs7211e-trackpad-module), which uses the same kind of signals.

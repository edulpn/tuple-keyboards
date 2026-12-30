# Controllers

[Home](../README.md) › Docs › [Platform design](design.md) › Controllers

Each half has one controller of the Pro Micro's size, on a board that has more pins than the Pro Micro's 18.

| build | controller | extra pins | firmware |
|---|---|---|---|
| wired | RP2040 board with the [RP2040 Community Edition](https://docs.qmk.fm/platformdev_rp2040) pinout and its bottom row: 0xCB Helios, Elite-Pi, Splinky, Frood, TENSTAR's RP2040 Pro Micro | 5 on the bottom edge | QMK |
| wireless | [nice!nano v2](https://nicekeyboards.com/docs/nice-nano/pinout-schematic), or its [clone](https://github.com/joric/nrfmicro/wiki/Alternatives) sold as SuperMini or ProMicro NRF52840 (nRF52840) | 3 in the middle | ZMK |

An RP2040 board without the bottom row, such as SparkFun's Pro Micro RP2040, doesn't have enough pins. This [list of controllers](https://github.com/bgkendall/keyboard_mcu_list) shows which boards have which extra pins.

**VCC has to give 3.3 V and RAW has to be USB's 5 V.** VCC feeds the module, and the trackpad takes 3.6 V at most. The board files of the [Helios](https://github.com/0xCB-dev/0xCB-Helios), [Splinky](https://github.com/plut0nium/0xB2) and [Frood](https://github.com/piit79/Frood) and the [Elite-Pi's pinout](https://blog.keeb.io/elite-pi-everyday/) mark VCC as 3.3 V.

**RAW may sit behind a fuse and a Schottky diode**, as on the [Frood](https://github.com/piit79/Frood) and, unless a jumper is closed, the [Helios](https://deskthority.net/wiki/Helios). That costs up to 0.45 V, going by the Helios' [diode](https://www.nexperia.com/pip/PMEG2010BELD) (0.49 V at most at 1 A), and the [LED supply](half-board.md#rgb) is worked out with both.

**The Liatris doesn't fit**, although it has the bottom row. As delivered, [its VCC pin gives 5 V and its RAW pin is not connected](https://splitkb.com/products/liatris), and it runs at 3.6 V, which leaves the trackpad no margin.

**Test an RP2040 board before soldering it in:** on USB, measure 3.3 V on VCC and 5 V on RAW, or a few tenths less with a diode before it. On a low-cost one, also try every pin. Some units of the TENSTAR one have [misplaced parts](https://github.com/bgkendall/keyboard_mcu_list) that leave GPIO 26 to 29 dead, and Tuple uses all four.

**Two firmwares** rather than one, because each is the mature choice on its side: ZMK describes its [wired split link](https://zmk.dev/docs/features/split-keyboards) as a recent addition for early adopters, and QMK has the better per-key RGB. A plugin says which firmwares it supports, and a build that asks for the other one stops with a message.

## How it sits on the board

The controller sits component side up on the `lhs` and component side down on the `rhs`. Flipping the board mirrors the socket's holes, and turning the controller over mirrors its pins, so every pin meets the same net, the extra ones included.

**The clone's middle holes** are 2 mm from where the nice!nano has them, so the half board has a set of three for each, joined together. From D7, the first one is 2.54 mm across on the nice!nano. On the clone it is 3.08 mm across and 1.99 mm towards D8, in a [footprint made from the manufacturer's board file](https://github.com/BlueDrink9/supermini-nrf52840-kicad). A [separately redrawn board](https://github.com/sasodoma/nrf52840-promicro) has it within 0.06 mm of that.

**The antenna** of the nice!nano is at the end away from USB, between D9 and D10, which is also where an RP2040 board has its bottom row. So on a wireless build there are five connected holes under the antenna.

- The half board keeps ground away there, on both faces. The pins at that end need their tracks, and the rows pass on the right on their way to the keys: thin lines, about a ninth of the area. The [board check](checks.md#the-board) allows no ground there and no more tracks than that.
- On [Tuple58](../keyboards/tuple58/README.md#the-bay) that end faces the bay, about 4 mm from the trackpad's edge. The range is tested by hand before the copper is fixed ([risk 5](roadmap.md#risks-to-settle-first)).

## Pins

This map puts every bus on pins that have the hardware function on the [RP2040](https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf) and are rated for high frequency on the [nRF52840](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/pin.html). Its other pins are rated for signals up to 10 kHz. The matrix lines and the module's two GPIOs are on those. That is plenty for a matrix line: ZMK pulses each column once per scan, 1 kHz at most. A module that needs a faster GPIO is limited to wired builds.

| hole | RP2040 | nRF52840 | use |
|---|---|---|---|
| D1 | GP0 | P0.06 | [link](power-and-link.md#link-between-the-halves) TX on wired builds, LED data of a [module](port.md#lights-on-a-module) on wireless ones |
| D0 | GP1 | P0.08 | link RX |
| D2 | GP2 | P0.17 | [module](modules.md#connector) SDA (I2C1) |
| D3 | GP3 | P0.20 | module SCL (I2C1) |
| D4 | GP4 | P0.22 | module MISO (SPI0) |
| D5 | GP5 | P0.24 | module chip select |
| D6 | GP6 | P1.00 | module SCLK (SPI0) |
| D7 | GP7 | P0.11 | module MOSI (SPI0) |
| D8 | GP8 | P1.04 | LED data on wired builds, COL5 on wireless ones |
| D9 | GP9 | P1.06 | COL1 |
| D21 | GP29 | P0.31 | ROW0 |
| D20 | GP28 | P0.29 | module GPIO 1 (analog on both) |
| D19 | GP27 | P0.02 | module GPIO 2 (analog on both) |
| D18 | GP26 | P1.15 | ROW1 |
| D15 | GP22 | P1.13 | ROW2 |
| D14 | GP20 | P1.11 | COL0 |
| D16 | GP23 | P0.10 | ROW3 |
| D10 | GP21 | P0.09 | ROW4 |
| bottom 1, joined to middle 1 | GP12 | P1.01 | COL2 |
| bottom 2, joined to middle 2 | GP13 | P1.02 | COL3 |
| bottom 3, joined to middle 3 | GP14 | P1.07 | COL4 |
| bottom 4 | GP15 | none | COL5 on wired builds |
| bottom 5 | GP16 | none | [which half](half-board.md#which-half-is-which) it is, on wired builds |

- A wired build uses all 23 of its pins. A wireless one uses 20 of its 21, as it needs no link, no pin for its side and no data for the keys' LEDs: D0 stays free. What a half doesn't need for itself is on the [module port](port.md).
- **COL5** is the one line without a pin of its own on the nRF52840 board. A [solder jumper](half-board.md#solder-jumpers) joins it to D8, whose LED data a wireless build doesn't use.
- **D16 and D10** are the nRF52840's NFC pins. The generated ZMK firmware sets them to ordinary use, which ZMK's nice!nano board [doesn't do by itself](https://zmk.dev/blog/2025/12/09/zephyr-4-1). Some current [leaks between the two](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/pin.html) when their levels differ, so both are rows, which sit at the same level while the keyboard sleeps.
- **D5** on the SuperMini also has a [battery voltage divider](https://github.com/sasodoma/nrf52840-promicro) on it. It should not matter: the module chip select is an output while a module uses it. When the controller starts it is [read once](modules.md#how-a-half-knows-its-module) with a pull-up of 11 to 16 kΩ, which any divider above 50 kΩ in all leaves high.
- Some RP2040 boards of the same size, the KB2040 among them, have other GPIOs at D15, D16 and D10. Each controller [plugin](code.md#the-plugin-interface) carries its own map from hole to chip pin.

# VIK

[Home](../README.md) › Docs › VIK

[VIK](https://github.com/sadekbaroudi/vik) is an open standard for joining a module to a keyboard: one connector, one order of signals, one kind of cable. The half board and all our modules' boards keep to it and carry its logo. This page has VIK's own checklists, filled in. **Nobody at VIK has reviewed them:** its certification is a review by its maintainers, which we haven't asked for.

## The half board

| [asked for](https://github.com/sadekbaroudi/vik#vik-keyboard-certification-card) | | Tuple58's half board |
|---|---|---|
| FPC connector, wired to the specification | required | **wired: yes. Wireless: all but 5 V and RGB.** One on each face, and only one is fitted |
| Breakout pins | recommended | no |
| Supplies SPI | required | yes |
| Supplies I2C | required | yes |
| I2C on the main board | discouraged | none |
| I2C pull-ups | for information | none, they are on the module |
| Supplies RGB | required | **wired: yes**, and without LEDs the [BYPASS jumper](half-board.md#solder-jumpers) has to be closed for it. **Wireless: no** |
| Extra GPIO 1 and 2 | required | analog and digital, on [every controller](controllers.md#pins). Our firmware uses them as digital |

**A wireless half has no RGB data and no 5 V.** VIK requires both lines, so a wireless build isn't fully VIK. It takes every module that needs neither. [Why](modules.md#connector).

## The modules

| [asked for](https://github.com/sadekbaroudi/vik#vik-module-certification-card) | | [knob](../plugins/modules/knob_ec11/README.md) | [trackpad](../plugins/modules/trackpad_tps43/README.md) | [trackball](../plugins/modules/trackball_34/README.md) |
|---|---|---|---|---|
| FPC connector | required | yes | yes | yes |
| Breakout pins | recommended | no | no | no |
| Uses SPI | optional | no | no | yes |
| SPI used for SPI only | strongly recommended | not used | not used | yes |
| Uses I2C | optional | no | yes | no |
| I2C used for I2C only | strongly recommended | not used | yes | not used |
| I2C pull-ups | required with I2C | not used | 4.7 kΩ | not used |
| Uses RGB | optional | no | no | no |
| Uses extra GPIO 1 | optional | digital | digital | digital |
| Uses extra GPIO 2 | optional | digital | digital | digital |
| Standard size and mounting | strongly recommended | no | no | no |

- **On another VIK keyboard** each of them works with firmware for it. The knob's push button is the exception: it has two wires of its own, as VIK carries no key matrix.
- **The size is our own,** as VIK's mounting holes don't fit the [bay](modules.md#bays). On another keyboard they need a holder made for them.
- **The trackball joins MOSI and MISO** through 4.7 kΩ, because its sensor has one line for both. Another chip on the same SPI bus still works, as its output is far stronger than that.

## The logo

![the half board's connector, with VIK's logo above it](../keyboards/tuple58/images/half-board-lhs.png)

It is printed beside the half board's connector on both faces, and once on each module's board. On the trackpad's adapter it is on the face that the trackpad covers, as the other one has no room. A [check](checks.md#the-modules-boards) fails when it is missing or covered, or when a connector's contacts aren't in VIK's order. A new module's board gets it with one line: `drawings=(vik.logo((x, y), "F"),)`.

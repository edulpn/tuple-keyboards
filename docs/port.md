# Module port

[Home](../README.md) › Docs › [Platform design](design.md) › Module port

The connector between a half and its [module](modules.md): 22 contacts on a flat cable. It carries every pin of the controller that the half doesn't need for itself, so that a later module doesn't need a new half board. It is Tuple's own; it isn't meant as a standard for other keyboards.

## The contacts

Counted on the half board, from the left, looking at the face with the connector and with the cable coming towards you. A module's connector has them the other way round.

| contact | | what it is |
|---|---|---|
| 1 | AUX | kept for later, joined to nothing |
| 2 | COL1 | the column of a module's push button |
| 3 | ROW3 | rows of the [matrix](half-board.md#matrix) |
| 4 | ROW2 | |
| 5 | ROW4 | also the row of a module's push button |
| 6 | SDA | I2C |
| 7 | SCL | |
| 8 | LED | data for lights on the module |
| 9 | 3V3 | from the controller, about 200 mA for the whole half |
| 10 | GND | |
| 11, 12 | RAW | the controller's RAW pin: 5 V on a wired build, the battery on a wireless one |
| 13 | GND | |
| 14 | 3V3 | |
| 15 | ROW0 | |
| 16 | ROW1 | |
| 17 | GPIO1 | digital or analog. By habit what a module calls with: "data ready", "moved" |
| 18 | MOSI | SPI |
| 19 | GPIO2 | digital or analog. By habit a module's reset |
| 20 | CS | SPI's chip select |
| 21 | MISO | |
| 22 | SCLK | |

Which pin of which controller each one is: [Controllers](controllers.md#pins).

## The rules

- **A bus that a module doesn't use is free.** Its lines are then plain GPIOs. A module without a sensor has up to six: GPIO1, GPIO2, SCLK, MOSI, SDA and SCL. Keys can be on the first four.
- **MISO and the chip select say which module it is.** Nearly every module holds one or both with 1 kΩ, [from a list](modules.md#how-a-half-knows-its-module). On any other they are free while the controller starts: nothing on its board pulls at MISO, and at the chip select at most towards 3.3 V.
- **The rows are shared** with the half's own keys. A module may only put its push button on them, with a diode, like [any other key](half-board.md#matrix).
- **I2C pull-ups are on the module.**
- **Logic is 3.3 V, LED data isn't always.** Behind the keys' RGB it comes from the last of them, at 5 V. Otherwise the controller gives it, at 3.3 V.
- **So a module's lights run from RAW,** through a buffer that is fed from RAW and reads both, such as the half board's own SN74LV1T34. Never put LED data on a pin that takes 3.3 V at most.
- **Beside LEDs under the keys,** a module that draws more than 8 mA makes those [darker](half-board.md#brightness), and about 40 mA is the most.
- **RAW comes through a resettable fuse for 0.4 A** on the half board, so a short in the cable or on a module trips it.
- **RAW is 3.0 to 5.25 V,** and stays on while a wireless half sleeps. What a module runs from it has to switch off together with 3V3, or it empties the battery.
- **The module's connector sits at most 9 to 11 mm to the right of the bay's middle,** depending on its height. Further out, the 50 mm cable is too short: both its ends are stiff for 8 mm, so it turns back only after that. A [check](checks.md#the-modules-boards) works it out for each module.
- **The mechanical side** is part of it as well: the connector lies on the [bay's middle line](modules.md#connector), and the module's own board has to fit the bay.

The [resolver](code.md#the-resolver) refuses a module that asks for something the port doesn't carry, that shares a line with something else, or that draws too much.

## If the cable is wrong

- **The wrong way round,** it joins contact 1 to 22, 2 to 21 and so on. The supplies are in the middle and mirror each other: RAW meets RAW, 3V3 meets 3V3 and ground meets ground. Every other contact meets a signal. So the module doesn't work, and nothing gets a supply that it isn't made for. A [check](checks.md#the-board) compares all 22.
- **One contact off,** RAW and 3V3 both meet ground. That is a short, and only RAW has a fuse. So before any power, look whether the cable sits straight and as deep on both sides, and [measure](building.md#9-modules) that VCC and GND aren't connected.
- **The other kind of cable,** with its contacts on opposite sides (type B), touches nothing at one end.

## Keys on a module

There are three ways, from the simplest to the largest:

| | on the port | up to | on the module | |
|---|---|---|---|---|
| **one push button** | COL1 and ROW4 | 1 key | a diode | that position is free on every half, whatever else the module does. The [knob](../plugins/modules/knob_ec11/README.md) uses it |
| **a line for each key** | GPIO1, GPIO2, SCLK and MOSI, whichever are free | 4 keys | nothing: each switch closes its line to ground | the controller's own pull-ups hold the lines. A key wakes a sleeping half like any other. The [four keys](../plugins/modules/keys_choc4/README.md) are made this way. For a switch that can stay closed the module brings weaker pull-ups, as the [toggles](../plugins/modules/switches_4/README.md) do |
| **a controller of its own** | SDA, SCL, and GPIO1 to call | 8 keys | the controller, its pull-ups | for a module whose keys and other parts need more lines than there are, or a driver that Tuple doesn't have. [How to make one](own-controller.md) |

**For a macro pad, take a line for each key.** It needs no diode, no chip and no code of its own, and a [bay](modules.md#bays) has room for four at the usual spacing.

**A module's [plugin](plugins.md) lists its keys,** each with its line and its place, and what they do in each layer. Every kind of module with keys has places of its own in the [keymap](firmware.md#the-keymap), on either half, so what they do is there whichever module is in. The keyboard's keymap can say otherwise. The [firmware check](checks.md#the-firmware) follows each one from its switch through the module's board and the port to the controller's pin.

## Lights on a module

LED data reaches the port on every build, by [solder jumper](half-board.md#solder-jumpers) where the half has no lights of its own:

| build | from | jumper |
|---|---|---|
| wired, with RGB | the last of the keys' LEDs, so the module's follow in the same chain | none |
| wired, without | the pin of the keys' LEDs, past their empty places | BYPASS |
| wireless | the pin of the link, which Bluetooth leaves free | LINK |

On a battery the lights need a switch on the module: an SK6812 draws [1 mA even when dark](half-board.md#rgb).

## What it has room for

[A test](../tests/test_port.py) resolves each of these on a wired, a wired RGB and a wireless build, with a push button beside all of it. Only the touch screen, whose light alone draws 120 mA, is [too much beside RGB](half-board.md#brightness):

- a trackpad with two buttons;
- a trackball with lights;
- a pointing stick with three buttons;
- a macro pad with lights;
- a macro pad with a screen;
- a knob with two keys and a screen;
- a touch screen;
- a joystick with two keys;
- a module with its own chip and lights;
- a motor for feedback, from RAW.

These are lines and current only, not designs. A kind of module that the firmware [doesn't know yet](modules.md#how-a-half-knows-its-module) needs a new one as well, unless it has a [controller of its own](own-controller.md). So does one with the ball's or the pad's sensor beside keys, a knob or a screen.

**What a wireless build has less of:** the nRF52840's GPIO1, GPIO2 and rows are [rated for 10 kHz](controllers.md#pins), so a fast signal goes on the lines of I2C or SPI there. One of its pins, D0, stays unused. It isn't on AUX, because on a wired build it is the link's.

## Connector and cable

- **Connector:** 22-pin FPC, 0.5 mm pitch, contacts at the bottom, 16 mm wide. JUSHUO's AFC01-S22FCA-00 ([C262668](https://www.lcsc.com/product-detail/C262668.html)), XUNPU's FPC-05F-22PH20 ([C2856804](https://www.lcsc.com/product-detail/C2856804.html)) or Hirose's FH12-22S-0.5SH. One footprint takes all three.
- **Cable:** 22 contacts, 0.5 mm pitch, contacts on the same side at both ends (type A), 50 mm ([C2857506](https://www.lcsc.com/product-detail/C2857506.html)).

**Why a ribbon and not wires:** the plug of a wired connector stands about twice as high, and there is no room for one under a trackpad.

**Why not [VIK](https://github.com/sadekbaroudi/vik),** the open standard that Tuple's first draft used? It has 12 contacts: no rows, nothing from the battery, and 5 V and LED data that a wireless half can't give. The knob's push button already needed two wires of its own. The price is that VIK modules don't plug in. An adapter could be made for those that need neither 5 V nor lights, and there is none so far.

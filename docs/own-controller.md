# A module with its own controller

[Home](../README.md) › Docs › [Modules](modules.md) › A module with its own controller

How to make a module that the keyboard's firmware doesn't know, without changing that firmware. The module has a controller that does the work, and tells the half over I2C what came of it: movement, scrolling, clicks, keys. A touchscreen, a joystick, a wheel of your own: to the half they are all the same.

**Take this way** when a part needs a driver that Tuple doesn't have. A few keys, a knob or a known sensor are simpler [without](port.md#keys-on-a-module).

The example is a [round touchscreen](../plugins/modules/own_controller/README.md). All of this has run in a [simulation](checks.md#the-firmware) of both sides, and on no real module yet.

## What it can say

| | |
|---|---|
| movement | of the pointer, to the right and towards the user. The [keys for its speed](pointing.md#making-it-yours), and the layers that make it scroll or slow down, work as for a ball |
| scrolling | sideways and up and down, four counts for a step |
| mouse buttons | left, right, middle, back |
| clicks of a knob | they do what the [keymap](firmware.md#the-keymap) says for a knob |
| eight keys | `F13` to `F20`, until the keymap says otherwise, with `modules={"own-controller": "..."}` |

It hears which layer is on, whether caps lock is, whether a screen may be lit just now, and whether it is in the right half.

## Wiring

| [port](port.md#the-contacts) | |
|---|---|
| 3V3, GND, RAW | supply. RAW is 5 V on a wired build and the battery on a wireless one |
| SDA, SCL | I2C at 400 kHz, with 4.7 kΩ to 3V3 on the module. The module is the target, at address `0x54` |
| INT, which is GPIO1 | the module pulls it low while it has something to say, and lets go of it otherwise. **It never drives it high** |
| MISO | 1 kΩ to 3V3: "[ask me on I2C](modules.md#how-a-half-knows-its-module)" |

The [small adapter board](../plugins/modules/own_controller/README.md) has the connector, the resistors and holes with names, so a module needs no board of its own for this. All signals are at 3.3 V.

**Current:** on a wireless half at most [50 mA from RAW](../plugins/controllers/nice_nano/README.md), and what runs from RAW has to switch off with 3V3, or it empties the battery while the half sleeps. Most screens with a controller draw more than that. A small controller with a sensor doesn't. On a keyboard with RGB it is about 40 mA, with [less light under the keys](half-board.md#brightness), which the firmware sees to. `python3 -m tuple_kb check` says whether a module still fits in with the other half's.

## The program

For a controller that is programmed in C, the module's side is written already, in [`controller/`](../plugins/modules/own_controller/controller):

- **`tuple_module.c`** counts and keeps what is said and heard. It knows nothing of any controller. Add it and `own.h`, the [description of the bytes](../tuple_kb/build/firmware/modules/core/own.h), to your program.
- **`touchpad/rp2040.c`** connects it to an RP2040's I2C with the Raspberry Pi Pico SDK. For another controller, write these forty lines again.
- **`touchpad/touchpad.c`** is the example: a touchscreen as a touchpad.

Your program calls these whenever something happens, and the rest takes care of itself:

```c
tuple_moves(x, y);              // since the last call
tuple_scrolls(0, 4);            // one step up
tuple_clicks(-1);               // a knob, one click back
tuple_button(0, true);          // the left button goes down
tuple_key(3, true);             // the fourth key goes down
```

- **Say things as the user sees them.** On the right half the module lies turned by half a turn, and `tuple_turned()` says so.
- **Hold a click for 20 ms or more.** The half reads how things are at that moment, so a button that is up again before it looks was never down.
- **A screen should be dark** while `tuple_lit()` is false.

To build the example, with the [Pico SDK](https://github.com/raspberrypi/pico-sdk) at 2.1.1:

```sh
cd plugins/modules/own_controller/controller/touchpad
PICO_SDK_PATH=/path/to/pico-sdk cmake -B build
cmake --build build
```

The finished file, `tuple_touchpad.uf2`, is in the [release](https://github.com/edulpn/tuple-keyboards/releases) too, made the same way by [CI](../.github/workflows/checks.yml).

## The protocol

- **To read,** the half writes one byte, `0`, and reads 13. It does so while GPIO1 is low, and now and then reads the first byte alone, to see whether the module is still there.
- **Movement, scrolling and clicks are counts** that go round and are never set back. The half takes the difference to what it read last, also after reads that failed, so nothing is lost. It tries again about once a second, and until then lets go of the buttons and keys.
- **While the module is being read, its answer doesn't change.** What happens meanwhile makes GPIO1 low again.
- **A module that has just started says so,** and the half then takes its counts as they are, and tells it the layer and the rest.
- **To tell it something,** the half writes two bytes: the layer, and three flags.

A module that starts late is found: the half asks every tenth of a second at first, and later once a minute.

# Module with its own controller (round touchscreen)

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › Module with its own controller (round touchscreen)

A round touchscreen with an RP2040 on it, as the example of a module that brings its own controller. What it does is up to the program on that one, and the keyboard's firmware stays as it is. [How to make another](../../../docs/own-controller.md) has a page.

![Tuple58 with the touchscreen on the left half and the 1.3 inch screen on the right one](images/case.png)

| from above | from below |
|---|---|
| ![the board from above](images/above.png) | ![the board from below](images/below.png) |

- **It is Waveshare's [RP2040-Touch-LCD-1.28](https://www.waveshare.com/wiki/RP2040-Touch-LCD-1.28),** 240 × 240 points and 32.4 mm across.
- **For a wired keyboard without RGB only.** We count 150 mA for it at full brightness, and a wireless half gives a module [50 mA from its battery](../../controllers/nice_nano/README.md). The [checks](../../../docs/code.md#the-resolver) refuse that build. They refuse it with RGB as well: [too little voltage](../../../docs/half-board.md#brightness) would be left for the last LED, even with every LED dark. A module of your own with a small controller [can work with RGB](../../../docs/own-controller.md#wiring).
- **The board behind it** is the same small adapter that the [1.3 inch screen](../screen_13/README.md#the-board-behind-it) has.

## Its program

[`touchpad.c`](controller/touchpad/touchpad.c) makes it a small touchpad: slide a finger to move the pointer, tap to click. **It shows no picture yet,** and it has been compiled but never run. The touchscreen can also have eight keys, `F13` to `F20` until the [keymap](../../../docs/firmware.md#the-keymap) says otherwise, a knob, scrolling, and it knows the layer: [what a program can say and hear](../../../docs/own-controller.md#what-it-can-say).

## Putting it together

1. **Load the program first,** over the module's own USB socket: hold its `BOOT` button while you plug it in, and copy the file `tuple_touchpad.uf2` onto the drive that appears. [How to build it or where to get it](../../../docs/own-controller.md#the-program). In the lid that socket is covered. **Never have it on USB while it is wired to the keyboard:** both would feed it.
2. **The adapter:** solder everything underneath, and [measure](../../../docs/building.md#9-modules) between the connector's pins.
3. **Five wires** of the module's 12-pin cable go to the adapter. Cut off the others, one at a time, so that no two bare ends touch:

   | adapter | module |
   |---|---|
   | `RAW` | `VSYS` |
   | `GND` | `GND` |
   | `SDA` | `GPIO16` |
   | `SCL` | `GPIO17` |
   | `INT` | `GPIO18` |

   `3V3` stays empty: the module makes its own.

   **Measure again before you plug it in:** `RAW` must not be joined to `GND`, `INT` or `3V3`. It carries 5 V, and the others go straight to the controllers.
4. **Try it** before it goes into the lid.
5. **Bezel:** four M2 inserts from below. Lay the module into it with the glass down, its USB socket to the left as you look at the finished left half, and to the right for the right half. Thin double-sided tape on the dark edge of the glass, cut into pieces of 10 mm that follow the round, keeps it in place.
6. Screw the bezel onto the lid from below with four **M2 × 4** screws. Longer ones come out through its face.
7. **Hot glue** in the four notches round the lid's window, from the module's edge to the bezel, holds it against your finger. It peels off again.
8. Stick the adapter to the module's back with foam tape, its connector facing down and **opening away from the module's USB socket**. From front to back it is in the middle of the lid, and sideways 8.7 mm off, on the side away from that socket. The tape is as thick as the gap: together with the module it fills 8.5 mm.

**Not known:** how thick the module is, as Waveshare's drawing doesn't say. There is room for 8 mm. Measure yours before you print.

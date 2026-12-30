# Roadmap

[Home](../README.md) › Docs › [Platform design](design.md) › Roadmap

What has to be proven before the design can rely on it, and the order things are built in. Each phase gets its own detailed plan before it starts.

## Risks to settle first

Each is a small experiment with a pass mark, done before the design that depends on it.

| | question | pass | if it fails, or how it was settled |
|---|---|---|---|
| 1 | Does the [link](power-and-link.md#why-usb-c) survive plugging in while powered? | in simulation, from both ends of the cable, no pin past what its datasheet allows | **Settled.** TRRS failed; a USB-C jack passes |
| 2 | Do the [LEDs](half-board.md#rgb) get enough supply, and data they can read? | in simulation, over USB's voltage range and the parts' tolerances: 3.7 V at the far half's last LED at the brightness cap, and data within the LED's limits | **Settled.** A diode in the supply has no room; a buffer chip passes. With a screen in either half the [cap is lower](half-board.md#brightness) |
| 3 | Does the [trackpad](modules.md#the-modules) sleep under ZMK? | on the bench, a TPS43 wired by hand to a nice!nano: 46 µA or less on average when untouched (twice the datasheet's low-power figure). Then in the keyboard's deep sleep, when the nice!nano switches the trackpad's supply off: nothing flows into it from the reset pin, which may still be high. The same for the [trackball's](../plugins/modules/trackball_34/README.md) sensor, with its reset and its chip select. No resistor holds those two while a controller starts, so look then too. That sensor also wants its 1.8 V to rise over at least 1 ms, and its regulator is probably faster: it has to start 100 times out of 100, with each firmware | change the driver, or a larger battery |
| 4 | Does the [controller](controllers.md#how-it-sits-on-the-board) fit face down, USB port included, and do its extra pins meet their holes on the nice!nano and on the clone? | clearance in the model and the published hole positions, then a printed and soldered sample | taller sockets, a cutout under the port, moved holes. **Settled in the model:** on a 2.5 mm header the sunk port of every supported controller clears the half board, and the [case check](checks.md#the-case) passes on both halves. The sample is still to be made |
| 5 | Do the holes under the [antenna](controllers.md#how-it-sits-on-the-board) and the trackpad next to it cost too much range? | on the bench, a controller with wires in those holes and a trackpad held 4 mm away: no missed keys in 500 presses, between the halves at 1 m and to a computer at 5 m, next to a bare controller for comparison. Repeated on the first half board, before the case | more distance between the bay and the controller |

A PS/2 pointing stick on the nRF52840 is a known sixth. Its clock runs at 10 kHz and more, which is too fast for the pins of the [module port's](port.md) two GPIOs, so it goes on one of the I2C lines. The timing is hard to meet, and the [ZMK driver](https://github.com/infused-kim/kb_zmk_ps2_mouse_trackpoint_driver) is third-party. It is settled when that module is designed.

## Phases

1. **Core:** the [design model](code.md#the-design-model), parts, plugin interface, resolver, layer test, CI. Done when [Tuple58](../keyboards/tuple58/README.md) resolves in all its builds and every resolver rule has a test that breaks it.
2. **[Risks](#risks-to-settle-first) 1 to 5**, alongside phase 1 where they need no code from it.
3. **[Half board](half-board.md):** placement, hand-laid copper, and the [checks](checks.md) of both halves as built, copper and circuit.
4. **[Modules](modules.md):** the trackball, the trackpad, the knob, the knob with a screen, the four keys, the sliders, the toggle switches, the dial, the 1.3 inch screen, and [one with its own controller](own-controller.md).
5. **[Case](case.md)**, with the bays.
6. **[Firmware](firmware.md)** for every build.
7. **[Ordering](ordering.md), the [build guide](building.md) and a release** with every file it takes.
8. **First build,** with risks 3 to 5 on the bench. It settles what the [firmware page](firmware.md#not-proven-yet) lists.

**1 to 7 are designed and pass their checks; the first build is next.**

After that, in no fixed order: the pointing stick, a second trackpad, the Choc version, Tuple42.

# Roadmap

[Home](../README.md) › Docs › [Platform design](design.md) › Roadmap

What has to be proven before the design can rely on it, and the order things are built in. Each phase gets its own detailed plan before it starts.

## Risks to settle first

Each is a small experiment with a pass mark, done before the design that depends on it.

| | question | pass | if it fails |
|---|---|---|---|
| 1 | Does a [TRRS link](power-and-link.md#link-between-the-halves) survive plugging in while powered? | in simulation, at every plug position, no pin more than 0.5 V above its chip's supply, or above 3.63 V on an unpowered half, and no 3.3 V supply above 3.63 V, with no clamp assumed inside the chip | another through-hole connector |
| 2 | Does the [series diode](half-board.md#rgb) give the LEDs enough data margin, and still enough supply? | in simulation, over USB's voltage range and the parts' tolerances: data high above 0.7 × the LED supply, and 3.7 V or more at the far half's last LED at the brightness cap | a buffer chip in the RGB group instead of the diode |
| 3 | Does the [trackpad](modules.md#first-modules) sleep under ZMK? | on the bench, a TPS43 wired by hand to a nice!nano: 46 µA or less on average when untouched (twice the datasheet's low-power figure) | change the driver, or a larger battery |
| 4 | Does the [controller](controllers.md#how-it-sits-on-the-board) fit face down, USB port included, and do its extra pins meet their holes on the nice!nano and on the clone? | clearance in the model and the published hole positions, then a printed and soldered sample | taller sockets, a cutout under the port, moved holes |
| 5 | Do the holes under the [antenna](controllers.md#how-it-sits-on-the-board) and the trackpad next to it cost too much range? | on the bench, a controller with wires in those holes and a trackpad held 4 mm away: no missed keys in 500 presses, between the halves at 1 m and to a computer at 5 m, next to a bare controller for comparison. Repeated on the first half board, before the case | more distance between the bay and the controller |

A PS/2 pointing stick on the nRF52840 is a known sixth: VIK's pointing-stick module puts its clock on the two GPIOs, which the nRF52840 rates for 10 kHz, the timing is hard to meet, and the [ZMK driver](https://github.com/infused-kim/kb_zmk_ps2_mouse_trackpoint_driver) is third-party. It is settled when that module is designed.

## Phases

1. **Core:** the [design model](code.md#the-design-model), parts, plugin interface, resolver, layer test, CI. Done when [Tuple58](../keyboards/tuple58/README.md) resolves in all three builds and every resolver rule has a test that breaks it.
2. **[Risks](#risks-to-settle-first) 1 to 5**, alongside phase 1 where they need no code from it.
3. **[Half board](half-board.md):** placement, hand-laid copper, routing, copper and circuit simulation.
4. **[Modules](modules.md):** the knob and the trackpad adapter.
5. **Case**, with the bays.
6. **Firmware** for the three builds.
7. **First build** and its release, with build guides.

After that, in no fixed order: tenting, the pointing stick, a screen, the second trackpad, the Choc version, Tuple42.

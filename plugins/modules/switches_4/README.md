# Four toggle switches

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › Four toggle switches

Four toggle switches that keep a layer on for as long as they are on.

![Tuple58 with the toggle switches on the left half and a trackball on the right one](images/case.png)

| from above | from below |
|---|---|
| ![the board from above](images/above.png) | ![the board from below](images/below.png) |

## What they do

**A switch is on when its lever points away from you,** on either half. Each works like a key that is held:

| | left | right |
|---|---|---|
| back | `scroll`: a ball scrolls instead of pointing | `aim`: a pointer goes slowly |
| front | `fn` | `system` |

- **It stays on whatever else you press,** also a key for the same layer. With two on, the later layer in the keymap counts: both front ones on is `system`, and not `boot` as with [the two keys](../../../keyboards/tuple58/README.md#the-keymap).
- **It doesn't wake a sleeping computer,** nor stop it from sleeping.
- **The keyboard's [keymap](../../../docs/firmware.md#the-keymap) can say otherwise,** with `modules={"switches-4": "..."}` in a layer. Any key will do, but it is held down all the time that the switch is on: `F13` for a program that listens for it, or `LCtrl`.
- **One that is on doesn't keep a wireless half awake,** and doesn't wake it. Its line has a resistor of 220 kΩ, so it costs 15 µA.

## The board

It hangs from the switches' own nuts, in the round opening of the half board, as the switches are too tall for the room above that.

- **The switches** are of the common MTS-102 type, on-on, with a thread of 6 mm and **straight, flat pins** 4.7 mm apart. The one in the parts list is Yuen Fung's `MT-0-102-A101-M200-RS`. Those with loops for wires don't go through the holes.
- **Resistors:** four of 220 kΩ, and two of 1 kΩ that tell the half [which module this is](../../../docs/modules.md#how-a-half-knows-its-module).

## Putting it together

**The steps say where things go on the left half.** A module goes into the right half turned by half a turn, so there left is right and the back is the front.

1. **Solder the small parts:** the cable connector on top, the six resistors underneath. [Measure](../../../docs/building.md#9-modules) between the connector's pins. **Contacts 20 and 21 must not be joined:** 2 kΩ between them is right on the four keys, but here it means that 3V3 and ground touch.
2. **Put the four switches into the lid from below** and fasten them with one nut each on top, with their pins in line from front to back. The nuts are 8 mm across and close together: use a thin open spanner, from the outside, one nut at a time. The pockets under the lid keep them from turning.
3. **Lay the board over their pins,** the connector towards the lid, and only then solder them. So they are where the lid wants them. Cut the pins short.
4. **The cable** goes down through the opening and folds away to the left under the half board (on the right half: to the right). Both its ends bend down, towards their bare contacts. The one for the half board goes round something 2 mm thick, [as for the trackball](../trackball_34/README.md#into-the-case). **The one for the module has to point straight down,** 85° or more, right where the connector lets go of it: bend it over the edge of a ruler, 5 mm from its tip. Flatter, it catches on the half board in the last millimetre. Bend each only once; a second cable is in the parts list for that reason.
5. Plug it into the half board, then into the module while you hold the lid beside it. Push the loop the same way under the half board with a finger, and lower the lid straight down, not from the side.

**To take the board out again,** unscrew the four nuts. The solder can stay.

**Not tried yet:** the fold of the cable, and whether the pins of the switches you buy are as thick as in the drawing (2.0 × 0.8 mm).

# Four low-profile keys (Choc)

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › Four low-profile keys (Choc)

![Tuple58 with the four keys on the left half and a trackball on the right one](images/case.png)

| from above | from below |
|---|---|
| ![the board from above](images/above.png) | ![the board from below](images/below.png) |

Two rows of two keys in the [bay](../../../docs/modules.md#bays), at the same spacing as the rest.

- **Low profile, so they are level with the other keys.** An MX switch on the lid would stand 6 mm above its neighbours, and its socket would touch the cable's connector on the half board. The switches are Kailh's Choc V1 (PG1350), with keycaps made for them, which are 18 × 17 mm.
- **Hotswap sockets** (Kailh CPG135001S30) and two 1 kΩ resistors go under the board, with the cable's connector between them. The resistors tell the half [which module this is](../../../docs/modules.md#how-a-half-knows-its-module). Each socket has two large pads, as easy to solder as the ones on the half board.
- **The switches hold the board.** They click into the [lid](../../../docs/case.md), which is 1.2 mm thick round them (Kailh allows 1.3 mm at most), and their pins go into the sockets. To put it together, lay the lid upside down over the four switches and press the board on, with a hand behind each switch.
- **What they do** without a word in the keyboard's [keymap](../../../docs/firmware.md): quieter, louder, mute and play; with `fn` held, previous, next, Home and End. The keymap can say otherwise, with `modules={"keys-choc4": "..."}` in a layer. To put them in a build, for its parts list and case: `--lhs keys-choc4` or `--rhs keys-choc4`, for [every step](../../../docs/code.md#commands).
- **Each has a [line of the port](../../../docs/port.md#keys-on-a-module) to itself,** and closes it to ground. So they need no diodes, and any of them wakes a sleeping half.

**Not tried yet:** the hole in the lid (13.9 mm), its thickness and the depth to the board (2.2 mm) are from Kailh's drawing CPG135001D01, for a body of 13.8 mm. Try one switch in the printed lid before soldering.

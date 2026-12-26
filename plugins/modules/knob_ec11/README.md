# Rotary knob with a push button (EC11)

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › Rotary knob with a push button (EC11)

An EC11 rotary encoder with a push button, the kind with five pins and two mounting tabs.

| from above | from below |
|---|---|
| ![the knob's board from above](images/above.png) | ![the knob's board from below](images/below.png) |

- **The encoder** goes on top. Its shaft is in the middle of the [bay](../../../docs/modules.md#bays); a nut on its bushing holds the board to the cover plate, so the board has no screws.
- **The cable connector** goes underneath. GPIO 1 and 2 are the encoder's A and B; the controller's own pull-ups hold them high.
- **The push button** is a key of the [matrix](../../../docs/half-board.md#matrix) and takes the bay's position there. Two wires join `BUTTON` to the 2-pin header in the half board's bay, either way round.

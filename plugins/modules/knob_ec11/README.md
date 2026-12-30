# Rotary knob with a push button (EC11)

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › Rotary knob with a push button (EC11)

An EC11 rotary encoder with a push button, the kind with five pins and two mounting tabs.

| from above | from below |
|---|---|
| ![the knob's board from above](images/above.png) | ![the knob's board from below](images/below.png) |

- **The encoder** goes on top. Its shaft is in the middle of the [bay](../../../docs/modules.md#bays); four M2 × 5 screws hold the board to posts under the [lid](../../../docs/case.md), with an M2 insert in each. Alps' [EC11E15244G1](https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/) has no thread on its bushing for a nut.
- **The knob is printed:** 18 mm wide, with grooves for the fingers, on its top and without supports. It covers the whole 20 mm shaft and ends 20 mm above the lid. Its bore has a flat side in the last 6 mm, like the shaft: turn it until it slides on, and push. Three thin ribs inside give a little and hold it. If your printer makes it too loose, put a strip of thin tape along the shaft. A bought one for a 6 mm shaft fits too, but unless its bore is 18 mm deep it stands clear of the lid.
- **The cable connector** goes underneath. The cable passes under the encoder's pins, so cut those short and put a piece of tape over them. GPIO 1 and 2 are the encoder's A and B.
- **Two 220 kΩ resistors** hold A and B high. A knob can rest with both contacts closed, and then each lets 15 µA through for as long as it stays there: through the controller's own pull-ups of about 13 kΩ it would be 250 µA each, more than the rest of a sleeping half.
- **That is less current than Alps asks for** (1 mA) to keep the contacts clean over the years, and there is no capacitor to smooth them. If a knob starts to skip steps, 10 kΩ resistors instead are the cure, and cost a wireless half some battery.
- **A 1 kΩ resistor** from MISO to ground tells the half [which module this is](../../../docs/modules.md#how-a-half-knows-its-module).
- **Turned,** it does what the keyboard's [keymap](../../../docs/firmware.md) says: keys, or the scroll wheel with `WheelUp` and `WheelDown`, one step for each click.
- **The push button** is a key of the [matrix](../../../docs/half-board.md#matrix) on the [port's own position](../../../docs/port.md#keys-on-a-module), with its diode underneath.

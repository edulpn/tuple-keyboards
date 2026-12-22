# RP2040 Community Edition board with the bottom row

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › RP2040 Community Edition board with the bottom row

The controller of the wired builds, with QMK. One per half: component side up on the `lhs`, down on the `rhs`.

- **Fits:** 0xCB Helios, Elite-Pi, Splinky, Frood, and TENSTAR's low-cost RP2040 Pro Micro. All have five pins on the bottom edge, and Tuple uses all of them.
- **Doesn't fit:** boards without that row, such as SparkFun's Pro Micro RP2040, and boards with other GPIOs at some pins, such as the KB2040. The Liatris doesn't either: [its VCC pin gives 5 V](../../../docs/controllers.md).
- **Test it before soldering it in:** on USB, measure 3.3 V on VCC and 5 V on RAW. On a low-cost board, try every pin too: some have misplaced parts that leave GPIO 26 to 29 dead, and Tuple uses all four.
- **Solder jumpers:** close 5 V, because its RAW pin is USB's 5 V, and on the right half also RHS. Leave [COL5](../../../docs/half-board.md#solder-jumpers) open.

# nice!nano v2, or its clone SuperMini nRF52840

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › nice!nano v2, or its clone SuperMini nRF52840

The controller of the wireless build, with ZMK. One per half: component side up on the `lhs`, down on the `rhs`.

- **The clone** is also sold as ProMicro NRF52840, and ZMK builds it as [`nice_nano`](https://zmk.dev/blog/2025/12/09/zephyr-4-1). Its three middle pins are 2 mm from where the nice!nano has them, so the half board has a set of holes for each.
- **Doesn't fit:** the "52840nano V1". Its 3.3 V pin isn't regulated and can reach 4.5 V.
- **Solder jumpers:** close [COL5](../../../docs/half-board.md#solder-jumpers), which has no pin of its own on this board. **Leave 5 V open:** its RAW pin is the battery. Anything that needs 5 V or LED data is refused.
- **NFC pins:** D16 and D10 are the chip's two NFC pins. The firmware has to set them to ordinary use (`nfct-pins-as-gpios`), which ZMK's `nice_nano` board doesn't do. Both are matrix rows, because some current leaks between them when their levels differ.
- **Slow pins:** the nRF52840 rates thirteen of the pins used here for signals up to 10 kHz only. The platform's [pin map](../../../docs/controllers.md#pins) puts the matrix, the module's GPIOs and nothing faster on them.

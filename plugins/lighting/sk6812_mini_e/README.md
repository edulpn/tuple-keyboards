# One SK6812 MINI-E per key

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › One SK6812 MINI-E per key

Optional, on wired builds only: the LEDs run from USB's 5 V. Leave them off and the keyboard works without RGB.

- **Current:** 36 mA per LED at full white and [1 mA when dark](https://cdn-shop.adafruit.com/product-files/4960/4960_SK6812MINI-E_REV02_EN.pdf). The firmware caps the brightness at 20 of 255, which is 3.8 mA per LED and about 220 mA for Tuple58's 58. With a screen in either half it [goes down to 12](../../../docs/half-board.md#brightness).
- **Not built yet:** the footprint is the one of Compose's RGB boards, and nobody has reported a working board so far.

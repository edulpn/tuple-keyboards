# Four sliders (Bourns PTA1543)

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › Four sliders (Bourns PTA1543)

Four sliders side by side, as on a mixer, each with 15 mm of travel.

![Tuple58 with the sliders on the left half and the scroll dial on the right one](images/case.png)

| from above | from below |
|---|---|
| ![the board from above](images/above.png) | ![the board from below](images/below.png) |

## What they do

From left to right: volume, screen brightness, the pointer's speed, the scrolling speed. Away from you is more. The keyboard's [keymap](../../../docs/firmware.md#the-keymap) can say otherwise, with two keys for each slider: one for a step towards you, one for a step away.

- **A slider sends steps, not a position,** as a computer has no key for "volume at 40 %". There are 20 from one end to the other.
- **So it can be out of step,** when you change the volume elsewhere, or after the keyboard was unplugged: nothing is sent at the start, wherever the sliders stand. **Push it to an end once:** there it sends 50 steps more than it needs to, as many as any of these systems has, and is right again.
- **Computers count differently.** Linux often has 20 steps for its volume, macOS 16 and Windows 50. On Windows the whole way is less than half of it, and the ends still are the ends.

## The board

- **The sliders** go on top. Each divides 3.3 V, and an ADC underneath, TI's ADS1115, reads all four over I2C. Its contacts are 0.5 mm apart, like the cable connector's.
- **They are Bourns' PTA1543-2015CPB104:** 100 kΩ, linear, with a metal lever of 15 mm. LCSC doesn't have them, and DigiKey lists only the same slider with 10 kΩ, [`PTA1543-2015CPB103`](https://www.digikey.ca/en/products/detail/bourns-inc/PTA1543-2015CPB103/3781165). Look for the one with 100 kΩ at Mouser, by its number. For a wired keyboard the one with 10 kΩ does as well. On a battery that would cost 1.3 mA all day long, and with 100 kΩ it is 0.13 mA.
- **Their knobs** are bought too: the usual ones for a lever 4 mm wide, at most 10 mm wide themselves.

## Putting it together

1. **The ADC first,** underneath, with its first pin at the printed mark: flux, little solder, and a look with the magnifier. Then the connector, the three resistors and the capacitor.
2. **Measure** between the connector's pins as [on the half board](../../../docs/building.md#6-measure-before-the-controller), and between the ADC's.
3. **The sliders** from above. Press each one flat on the board before soldering, or its body doesn't go through the lid. Cut their pins short underneath.
4. **Four M2 inserts** in the posts under the lid. Put the board in from below, the four bodies through their windows, and screw it on with four M2 × 5 screws.
5. **The knobs last,** from above.

**Not tried yet:** whether the bodies slide through the windows, which are 0.2 mm wider on each side, and how the steps feel.

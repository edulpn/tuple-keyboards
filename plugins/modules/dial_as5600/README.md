# Scroll dial on a ball bearing

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › Scroll dial on a ball bearing

A flat dial, 38 mm wide, that turns on a ball bearing without clicks, and scrolls.

![Tuple58 with the sliders on the left half and the dial on the right one](../sliders_4/images/case.png)

| from above | from below |
|---|---|
| ![the board from above](images/above.png) | ![the board from below](images/below.png) |

- **It scrolls with 32 steps in a turn,** clockwise for down. `system` and the [keys for the pointer](../../../docs/pointing.md#making-it-yours) set its speed and its direction, as for a ball.
- **There is a dent for one finger,** to spin it round, and grooves at the edge for two.
- **A magnet in its axle** turns over a sensor, an AS5600 of ams, that sees which way it points. Nothing touches, so nothing wears out.
- **It doesn't wake a sleeping half.** Press a key first.
- **On a battery** the sensor rests by itself after a minute.

## Parts to look out for

- **The magnet has to be magnetised across,** which shops call *diametric* or *diametrically magnetized*. The common ones have their poles on the flat faces, look just the same and don't work: the sensor would see no change. It is 6 mm wide and 2.5 mm high.
- **The bearing** is a 608, the size in skates and fidget spinners. One with metal or no shields spins longer than one with rubber seals, and longer still without its grease.

## Printed parts

Without supports, lying as the files have them, like the [case](../../../docs/case.md#printing):

| file | |
|---|---|
| `…-lid-dial-as5600` | the lid with the bearing's seat |
| `…-dial-as5600-dial` | the dial |
| `…-dial-as5600-dial-axle` | its axle, which holds the magnet |

## Putting it together

**You need** thin and gel superglue.

1. **Solder everything on the upper side:** the cable connector, then the sensor with its first pin at the printed mark, then the three resistors and the capacitor. [Measure](../../../docs/building.md#9-modules) between the connector's pins.
2. **Glue the magnet into the end of the axle,** flush with it. Thin superglue holds it.
3. **Press the bearing into the lid** from above, down to its ledge. Fix it with three small drops of gel superglue between its outer ring and the lid, and none near the balls. That glue holds the dial when somebody lifts the keyboard by it.
4. **Push the axle through the bearing** from above, until its six-sided head lies on the inner ring. Put a small drop of glue there, again only on the inner ring.
5. **Four M2 inserts** go into the posts under the lid. Screw the board to them with four M2 × 5 screws, the sensor towards the magnet and the cable connector to the left (on the right half: to the right). There is 1.35 mm between the two; the maker asks for 0.5 to 3 mm.
6. **Put the dial on the axle's head.** It stands on the collar round the head's foot, 1 mm clear of the lid, and the head ends flush with its top. When it turns freely, fix it with a drop of glue.
7. **Cable and lid** go in [like the trackball's](../trackball_34/README.md#into-the-case): the board hangs at the same depth, and its cable takes the same way.

**Not tried yet:** how well the printed axle fits the bearing (it is 0.1 mm thinner than the bore), and whether 32 steps are a good number.

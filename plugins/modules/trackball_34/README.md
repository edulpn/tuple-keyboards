# 34 mm trackball

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › 34 mm trackball

A 34 mm ball on three bearings in the lid, read by a laser sensor underneath, a PixArt PMW3610. All of it is printed but the ball, the screws and the [sensor's board](#the-sensors-board).

![Tuple58 with the trackball on its right half](images/case.png)

*Drawn from the CAD model. Nobody has built one yet.*

## The ball

![the right half, cut open through the middle of the ball](images/cut.png)

- **20 of its 34 mm stand above the lid.** Its widest part is 3 mm above the lid, so nothing covers it and it lifts out by hand for cleaning. That also means that it falls out when the keyboard is turned over: for that there is the [carrying ring](#printed-parts).
- **It is sunk through the half board,** which has a round opening for it under the [bay](../../../docs/modules.md#bays). On top of a closed board it would stand about 12 mm higher.
- **34 mm** is the size of the ball in Logitech's M570, M575 and MX Ergo, so there are replacements in many colours, such as Perixx's PERIPRO-303. A ball made for a mouse has the surface that such a sensor needs; a plain billiard ball may not.
- **Three bearings** hold it, 25° below its middle. Each is a small printed bar with a round rim that the ball slides on. **For daily use, print the other kind,** which takes a 2 mm ceramic ball glued into its end, as trackball mice have: by our estimate the ball then rolls with about half the force, and a push from above doesn't lift it off a bearing. One from the side, from less than about 40° above its middle, still can, and then the pointer jumps: a hand rests on top. Three ceramic balls cost a few dollars. The printed ones are enough to try it with.

## The sensor's board

| from above | from below |
|---|---|
| ![the sensor's board from above](images/above.png) | ![the sensor's board from below](images/below.png) |

25.6 × 25.9 mm, screwed under the cup. The screws press the sensor's lens against the cup's end, which sets its distance from the ball: 2.4 mm.

- **The sensor** goes in from below and the lens on top, through the cutout. It draws 0.6 mA while the ball moves.
- **Two small regulators** make 1.8 V for the sensor and 3.0 V for its data pins. Those take 3.3 V at most, and a controller may give a little more.
- **One data line:** the sensor sends and receives on the same pin. It is on MISO, and MOSI reaches it through 4.7 kΩ, so that it can answer while the controller holds MOSI. With the resistor the clock is 500 kHz at most, a quarter of what the sensor can do and plenty for it. The [circuit simulation](../../../docs/checks.md#circuit-simulation) has the figures.
- GPIO 1 says that the ball has moved, GPIO 2 is the sensor's reset.

**Where to get the sensor:** LCSC lists it but is often out of stock. Resellers on eBay, AliExpress and Alibaba have the `PMW3610DM-SUDU`, often together with its lens, the `LM18-LSI`. Make sure that the lens is included, as nothing works without it. A ready-made breakout board doesn't fit in the cup.

## Printed parts

Lying as the files have them, without supports, like the [case](../../../docs/case.md#printing):

| file | how many | |
|---|---|---|
| `…-lid-trackball-34` | 1 | the lid with the cup |
| `…-trackball-34-bearing` | 3 | what the ball slides on |
| `…-trackball-34-bearing-for-2mm-ball` | 3 | instead of those, for ceramic balls |
| `…-trackball-34-bearing-gauge` | 1 | holds the ball at the right height while you glue the bearings in |
| `…-trackball-34-carrying-ring` | 1 | holds the ball in on the way. Put it over the ball with its tabs in the notches, and turn it until it stops. The ball also turns with it on, so it may stay there |
| `…-trackball-34-cup-to-try` | 1 | the cup without the lid |

**Measure the gauge's peg** with a caliper: it is the thin end, and has to stand 2.4 mm above the round step below it, 0.1 mm more or less. The sensor sees the ball well only at that distance, and this is the one print that sets it.

**Print `cup-to-try` with three bearings and the gauge first,** and lay the ball in it. It is a small print, and shows whether your printer's holes fit before you order boards or print a lid. Hold the gauge under it by hand for that: it needs no inserts yet.

## Putting it together

1. **Solder the small parts,** all on the upper side: the cable connector first, as far from the sensor's holes as its pads allow, then the two regulators, the resistor and the capacitors. Each has its value beside it: `4u7` is 4.7 µF and `1V8` is 1.8 V. **The regulators look the same,** so take them out of their bags one at a time: swapped, they destroy the sensor. Where two capacitors stand side by side, a printed line runs between them.
2. **Measure before any power.** Between neighbouring contacts of the connector there must be no connection, except between 11 and 12, the two in the middle; touch its solder joints, as [on the half board](../../../docs/building.md#6-measure-before-the-controller). Then take a half that already works, with its power off, and plug this board in with the flat cable, contacts down at both ends. **The connectors:** fold the bar up with a fingernail, push the cable in straight until it stops, and fold the bar down. It breaks if the cable is pulled or pushed with the bar down. Now VCC and GND at the controller must not be connected: a cable that sits one contact off joins them.
3. **Measure the regulators, before the sensor goes in.** Switch that half on. Between the two legs on the same side of each regulator there have to be **1.8 V at the one marked `1V8`** and **3.0 V at the one marked `3V0`**. Then switch it off and unplug the board.
4. **Sensor:** from below, with its lens side up. Its first pin goes in the hole marked `PIN 1`. **It also fits turned the wrong way round,** so look twice. Leave its two protective tapes on. Its pins are soldered on the upper side, and one row of them is 0.6 mm from the connector's contacts. So cover those contacts with a strip of polyimide (Kapton) tape first, hold a fine tip from the cutout's side, away from the plastic, and use little solder. **Then take that strip off again,** or the next step can't find a fault.
5. **Measure again,** without the cable and with the sensor's own two tapes still on: the sensor's third pin, SCLK, against the connector's two middle contacts, 11 and 12. There must be no connection. Those contacts carry 5 V or the battery once the cable is in, and are close to the pins you soldered by hand. Then the second pin against the ninth and fourteenth contacts, which carry 3.3 V, and the first pin against the fifth contact, a line of the keys: none there either.
6. **Inserts:** four M2 into the posts under the lid.
7. **Bearings:** smooth the rims with fine sandpaper, or glue the ceramic balls in with a little gel superglue and let it dry. If one doesn't go into its hole, open that with a 2 mm drill, turned by hand. Then set them to their height:

   ![the cup cut open: the orange gauge holds the ball up while toothpicks push the green bearings against it](images/gauge.png)

   - Lay the lid across two books, so that nothing touches the cup from below. Screw the gauge under the cup, where the sensor's board goes later, with its peg up. Push the three bars into their holes from inside, all the way, and lay the ball in. It rests on the peg.
   - Behind each bar is a small hole in the outside of the cup. Put a small drop of **gel** superglue on the tip of a wooden toothpick; thin glue would run along the bar to the ball. Push the bar against the ball with it, through that hole, until it just touches. The ball must not rise off the peg. **Hold it for half a minute and leave the toothpick in,** as the hole slopes and the bar would slide back without it.
   - Turn the ball a little every minute until all three are dry. Then take the gauge off and cut the toothpicks off flush with the cup.
   - **Measure what counts:** take the lid in one hand, with the ball in and a finger lightly on it. With the other hand, set the end of the caliper on the flat end of the cup from below and push its depth rod against the ball. It has to be 2.4 mm, 0.1 mm more or less; the smallest reading is the right one. If it isn't, drill out the glue behind the bars with the 2 mm drill, push them out towards the ball's side, and set all three again.
8. **Lens:** take **both tapes** off the sensor, one over the laser and one over its window, and don't touch what is under them. Put the lens on, and turn it round if it doesn't lie flat. Then the board under the cup, with four M2 × 5 screws, crosswise. **From here on the sensor gets power: never without its lens, and don't look into the cup while it is on.** It is a laser, and you can't see its light.
9. **Try it,** before there is a case round it. Lay the half on two books with the opening between them, plug the cable in as below, set the lid down into the opening and lay the ball in. The pointer has to follow it, both ways. If it doesn't, take all power off, as [before you change a module](../../../docs/daily-use.md#changing-a-module), and measure the 2.4 mm again without the sensor's board. The lens has to touch the cup when that is back on. When the pointer follows, take the lid off, a little to the side as below, and unplug it again.

### Into the case

Once the [frame is on](../../../docs/building.md#10-case):

1. **Bend the cable first,** as the first few millimetres of its ends are stiff. The end for the half board goes down, towards its bare contacts: bend it round something 2 mm thick, as the opening begins 2 mm from the connector. The end for the sensor's board stands up, away from its contacts: bend it over the edge of a ruler, 5 mm from its tip, until it is nearly upright, 75° or more. Flatter than that, it sticks out too far for the lid to go in. **Bend each end once and leave it bent:** the wires in it can break if it is folded again and again, and that is what the spare cable is for.
2. **Plug it in,** contacts down at both ends: first into the half board, then, with its other end up through the opening, into the sensor's board. Then push the loop between them down through the opening with a finger, before the lid is in the way. In our simulation of the cable it then stays under the board by itself; left alone, it folds above the connector, where the lid pinches it.
3. **Lid:** hold it level, about 1 mm away from the cable's side, and lower it. About 2.5 mm before it is down the cable's end is under the half board: move it back and lay it down. The rest of the cable folds away under the board.
4. Five M2 × 6 screws, and lay the ball in.

## What it does

It moves the pointer, and scrolls while `Enter` or `fn` is held. That, the mouse buttons and the keys that set its speed are the same for every [pointing module](../../../docs/pointing.md).

## Driver

Neither firmware has one that fits, so [ours](../../../tuple_kb/build/firmware/pointing/core/pmw3610.c) serves both. It moves the pins itself, as the controllers' SPI can't go as slow as the data line needs. A [test](../../../tests/test_pointing.py) runs it on the computer against a [simulated sensor](../../../tests/pointing/ball.c).

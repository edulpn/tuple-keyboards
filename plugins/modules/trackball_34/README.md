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
- **Three bearings** hold it, 30° below its middle. Each is a small printed bar with a round rim that the ball slides on. **If you want it to run lighter,** print the other kind, which takes a 2 mm ceramic ball glued into its end, as trackball mice have. Both hold the ball equally high and can be changed at any time.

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
| `…-trackball-34-carrying-ring` | 1 | holds the ball in on the way. Put it over the ball with its tabs in the notches, and turn it until it stops. It comes off again to use the ball |
| `…-trackball-34-cup-to-try` | 1 | the cup without the lid |

**Print `cup-to-try` with three bearings first,** and lay the ball in it. It is a small print, and shows whether your printer's holes fit before you order boards or print a lid.

## Putting it together

1. **Solder the small parts,** all on the upper side: the cable connector first, then the two regulators, the resistor and the capacitors. Each has its value beside it: `4u7` is 4.7 µF and `1V8` is 1.8 V. **The regulators look the same,** so take them out of their bags one at a time: swapped, they destroy the sensor.
2. **Sensor:** from below, with its lens side up. Its first pin goes in the hole marked `PIN 1`. **It also fits turned the wrong way round,** so look twice. Leave its two protective tapes on.
3. **Inserts:** four M2 into the posts under the lid.
4. **Bearings:** smooth the rims with fine sandpaper, or glue the ceramic balls in with a little superglue and let it dry. Push the bars into the cup from inside until they sit on the ground of their holes.
5. **Lens:** take **both tapes** off the sensor, one over the laser and one over its window, and don't touch what is under them. Put the lens on, then the board under the cup, with four M2 × 5 screws, crosswise.
6. **Measure** with the cable not plugged in: the sensor's third pin, SCLK, against the connector's two middle contacts, 11 and 12. There must be no connection. Those contacts carry 5 V or the battery once the cable is in, and are close to the pins you soldered by hand. Then the second pin against the ninth and fourteenth contacts, which carry 3.3 V: none there either.
7. **Cable:** the first few millimetres of its ends are stiff. Bend the half board's end down by hand first, round something 2 mm thick, as the opening begins 2 mm from the connector. Plug it into the half board, bring its other end up through the opening, and plug it into the sensor's board. Its contacts face down at both ends.
8. **Lid:** the cable's stiff end sticks out of the sensor's board, so the lid doesn't go straight down. Hold it about 1.5 mm away from the cable's side, with that side a little lower. Once the end is under the half board, move the lid back and lay it down. The rest of the cable folds away under the board.
9. Lay the ball in.

If it doesn't move the pointer, look at the ball's distance first: the lens has to touch the cup.

## What it does

Nearly the same with both [firmwares](../../../docs/firmware.md):

- **The ball moves the pointer,** at 800 counts per inch.
- **Hold `fn` and it scrolls,** a step per 2 mm.
- **While it moves, and 1.5 s longer, the `mouse` layer is on.** It puts the left button on the inner thumb key beside the ball, `]`, and the right one on the same key of the other half, `[`. The letters stay letters, so whoever goes on typing doesn't click. The middle button is on `fn` and `S`. Shift, Ctrl, Alt, Gui and `fn` leave the layer on, so Shift and a click go together. With any other key typing goes on as usual: ZMK switches the layer off at once, and QMK as soon as the ball lies still. A nudge doesn't switch it on, and neither does the ball within 0.2 s of a key.

The keys of that layer are in the keyboard's [keymap](../../../keyboards/tuple58/keymap.py), and the times and the speed in the module's [description](cartridge.toml).

## Driver

The [firmware](../../../docs/firmware.md#how-it-is-made) has its own for this sensor, [`pmw3610.c`](../../../tuple_kb/build/firmware/cartridge/core/pmw3610.c), the same for QMK and ZMK. It moves the pins itself, as slowly as the one data line needs. A [test](../../../tests/test_cartridge.py) runs it on the computer against a [simulated sensor](../../../tests/cartridge/ball.c).

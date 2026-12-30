# Build guide

[Home](../README.md) › Docs › [Platform design](design.md) › Build guide

From loose parts to a keyboard. [Ordering](ordering.md) has what to get first.

**Nobody has built one yet.** The steps follow from the design and its [checks](checks.md), and will change with the first build.

**Tools:** a soldering iron with a fine tip, thin solder, flux, tweezers, a multimeter, side cutters, a screwdriver for each screw (for the M3 ones, one whose shaft is at least 25 mm long and thinner than 6 mm: their heads lie deep in the case, where a common bit doesn't fit), a magnifier, tips for the iron that fit M2 and M3 inserts (the M2 one no wider than 3.8 mm over its last 4 mm: the lid's inserts sit down a narrow hole), a paper clip for the reset button. Tape to cover the encoder's pins, for a knob. For the dial thin and gel superglue, for the toggle switches a thin open spanner of 8 mm, for the touchscreen a hot glue gun. For the trackball also polyimide (Kapton) tape, a caliper, fine sandpaper, a needle, a 2 mm drill, three wooden toothpicks and gel superglue.

**On this page:** [1 Sort the boards](#1-sort-the-boards) · [2 Small parts](#2-small-parts) · [3 Jumpers](#3-solder-jumpers) · [4 Large parts](#4-large-parts) · [5 Battery](#5-battery-wireless-only) · [6 Measure](#6-measure-before-the-controller) · [7 Controller](#7-controller) · [8 Try it](#8-try-it) · [9 Modules](#9-modules) · [10 Case](#10-case) · [Taking it apart](#taking-it-apart) · [Wireless later](#from-wired-to-wireless-later) · [If something doesn't work](#if-something-doesnt-work)

## 1. Sort the boards

Both half boards are the same. Lay them down with the thumb keys towards you:

- **left half (`lhs`):** the controller's place is on the right;
- **right half (`rhs`):** turned over, so that it is on the left.

Write `L up` and `R up` on the faces you now see. **What faces you is the upper side from here on, and the other one the underside.** Nearly every part can be soldered on the wrong face, so look at those letters each time. The board says so too, under its opening: the face you now see has `lhs → switches on this side` on the left half, and `rhs → switches on this side` on the right one.

## 2. Small parts

All of these go on the **underside**, on both halves. They have pads on both faces; use only the underside's. Which of them a build has is in its [parts list](../keyboards/tuple58/parts.md).

1. **Diodes:** the stripe on the part goes on the side with the printed stripe.
2. **Resistors, capacitors, fuses, and the link's two surge diodes** (`TVS`): either way round. The value is printed beside each place, except for the capacitors beside the LEDs: those are all 100 nF. The larger `FUSE` is the link's, the smaller one beside the battery switch the module port's.
3. **LED buffer** (RGB only): pin 1 at the short printed line.
4. **LEDs** (RGB only): they lie in their cutouts and shine up through the board. One of its four legs is cut at a slant: that is [ground](https://cdn-shop.adafruit.com/product-files/4960/4960_SK6812MINI-E_REV02_EN.pdf), and goes to the pad with the printed corner. They don't stand much heat (the same data sheet allows 240 °C for ten seconds), so touch each leg briefly and let the LED cool before the next one.
5. **Hotswap sockets:** press each one flat on the board before soldering, and give both pads plenty of solder. They take the force of every switch that goes in.

## 3. Solder jumpers

Close them with a drop of solder across the two pads, on either face:

| build | left half | right half |
|---|---|---|
| wired, with or without RGB | 5 V | 5 V, RHS |
| wireless | COL5 | COL5 |

BYPASS and LINK stay open: they are for a [module with lights](port.md#lights-on-a-module), and none of ours has any. With RGB, closing either puts 5 V on a pin that takes 3.3 V. **Never close 5 V on a wireless build:** it puts the battery on lines that aren't made for it. [What each one does](half-board.md#solder-jumpers).

## 4. Large parts

| part | side | note |
|---|---|---|
| module connector | upper | pads 0.5 mm apart: flux, little solder, and check for bridges with a magnifier. Do it before the parts around it. Mind its bar: it only folds up, and holds the cable when it is folded down again |
| USB-C jack (wired) | upper | its mouth at the board's edge. It has to lie flat. Its pins are 0.85 mm apart: flux, little solder, and a look with the magnifier |
| slide switch (wireless) | upper | the lever points out at the back |
| battery socket (wireless) | underside | see the next step |
| reset button | underside | either way round |

## 5. Battery, wireless only

A battery that is the wrong way round destroys the controller.

1. **The socket** goes on the underside, in the two holes inside the outline printed there. The third hole stays empty.
2. **The plug:** hold the battery's plug to the socket. Its red wire has to meet the `+` printed on the underside. If it doesn't, lift the two contacts out of the plug with a needle and swap them, one at a time so that they never touch.
3. Don't plug it in yet.

## 6. Measure before the controller

With the multimeter, at the holes where the controller will be. The names are printed beside them, on both faces; on the right half everything is the other way round.

| between | has to be |
|---|---|
| RAW and GND | no connection |
| VCC and GND | no connection |
| RAW and VCC | no connection |
| each pin of the module connector and the next one | no connection, except between 11 and 12, the two in the middle |

A capacitor can make the meter beep for a moment. For the connector, touch its solder joints with the points of the probes, or with a needle held against each. A bridge there gives no other sign than a dead row, or a module that does nothing.

**Wireless:** plug the battery in and slide the switch on. Between RAW and GND there have to be **3.0 to 4.2 V, plus on RAW**. With minus in front of the figure, stop and go back to step 5. Then unplug it again.

**Wired:** connect the halves with the link cable. RAW is joined to the other half's RAW, D1 to the other half's D0, and D0 to its D1 (about 1.4 kΩ, for the two 680 Ω resistors on the way). Then take the cable out: on each half, D1 and D0 must not be connected. About 1.4 kΩ there is a solder bridge at the jack.

## 7. Controller

1. [Test it](controllers.md), and [put the firmware on it](firmware.md#putting-it-on), while it is still loose. The first time works differently from later ones.
2. Break the header into two rows of 12, and a short one for the extra pins: five at the end of an RP2040 board, three in the middle of a nice!nano or its clone.
3. **Left half:** the controller's components face up. **Right half:** they face down. On both, its USB port is at the back.
4. Put the headers in the board from above, **their long ends down**, so that the plastic lies on the board, and the controller on top. Solder one pin at each end, check that it lies level, then the rest. Cut off what sticks out by more than 1.5 mm, above and below: there is a lid over it, and the case's floor is under it.

The clone's three middle pins are 2 mm away from the nice!nano's. The board has holes for both; use those that line up.

## 8. Try it

Before the case, touch the two pads of each hotswap socket with tweezers. Each has to type its key.

- **Wired:** connect the link cable first and USB second, and **only one half to USB**.
- **Wireless:** connect the **right half** by USB. Only that one [talks to the computer](pointing.md#which-half-talks-to-the-computer). The other one has no power of its own yet, so plug its battery in and slide the switch on. When everything works, switch it off and unplug the battery again.

A key that is dead: look at its diode and its socket. A whole row or column: look at the controller's pin.

**With RGB,** all 29 LEDs of a half have to light as soon as it has power. They pass the data on from one to the next, so look at the first dark one and the one before it. Do this before the case: later they are hard to reach.

## 9. Modules

Each has its own small board, and its page has the details: [knob](../plugins/modules/knob_ec11/README.md), [trackpad](../plugins/modules/trackpad_tps43/README.md), [knob and screen](../plugins/modules/knob_oled/README.md#the-screen), [four keys](../plugins/modules/keys_choc4/README.md), [sliders](../plugins/modules/sliders_4/README.md#putting-it-together), [toggle switches](../plugins/modules/switches_4/README.md#putting-it-together), [dial](../plugins/modules/dial_as5600/README.md#putting-it-together), [1.3 inch screen](../plugins/modules/screen_13/README.md#putting-it-together), [touchscreen](../plugins/modules/own_controller/README.md#putting-it-together), [trackball](../plugins/modules/trackball_34/README.md#putting-it-together). The trackball's page has its own steps up to the lid, so skip these for it and go on with the case. The pages of the sliders, the switches, the dial and the two screens have theirs too: take only steps 5 and 6 from here.

1. **Solder the small board:** the cable connector and the small parts underneath, the encoder or the trackpad's six wires on top. Then measure between the connector's pins as [on the half board](#6-measure-before-the-controller). Two readings are right and no bridge: about 2 kΩ between 20 and 21 on the four keys, and about 9.4 kΩ between 6 and 7 on every board with I2C: those of the trackpad, the screens, the sliders, the dial and the touchscreen. On the toggle switches' board nothing joins 20 and 21.
2. **Trackpad:** each wire joins two pads of the same name. **On an older trackpad two of them cross,** so [read its names first](../plugins/modules/trackpad_tps43/README.md#the-wires). Don't stick it to the lid yet.
3. **Knob:** the diode's stripe goes on the side with the printed one. Cut the encoder's pins short and tape them over.
4. **Four keys:** the sockets and the two 1 kΩ resistors go underneath. The resistors go in either way round.
5. **Measure** with the cable in and no power anywhere: VCC and GND at the controller must not be connected. A cable that sits one contact off joins them.
6. **Try it.** The cable's contacts face the board at both ends: down on the half board, up on the module's board. Where the connector is on top of that board, as on the toggle switches and the dial, they face down there too. At each end fold the connector's bar up with a fingernail, push the cable in straight until it stops, and fold the bar down. It breaks if the cable is pulled or pushed with the bar down.

## 10. Case

**Inserts,** with a soldering iron, in line with their hole and flush. Try one in a spare print first: the posts are thin, and a hot or crooked insert splits them.

| where | insert |
|---|---|
| the frame's seven holes, from below | M3 |
| the plate's four holes, from below | M2 |
| the frame's five holes round the lid, from above | M2, pushed on down to where the hole narrows, its top 3.6 mm below the frame's |
| the four posts under the lid of the knob, with or without a screen, the trackball, the sliders and the dial | M2 |
| the four holes of the touchscreen's bezel, from below | M2 |

**Foam,** 5 mm wide: on the tub's ledge, under the frame's edge opposite it, on the three pillars, and on the end of the post under the lid, which holds the board down beside the reset button. The ledge is narrower than the tape in a few places: trim it there.

**Soft foam under the keys,** against a [hollow sound](case.md#sound): print `tuple58-foam.pdf` at 100 %, check the 100 mm line on it with a ruler, and cut the sheet out with scissors, one for each half. It lies on the raised part of the tub's floor and needs no glue: the screw posts and the board keep it in place. Take soft **open-cell** foam, the kind you can breathe through. Closed-cell foam, such as EVA, takes in much less sound and pushes the board up.

**Quieter and heavier still, if you like:** a sheet of butyl for cars, 2 mm thick and sticky on one side, under the soft foam. Cut it by the same page, but leave out the outermost column of keys, where there is no room for both.

**Together,** each half:

1. Lay the soft foam into the tub. Then screw the board under the plate with the four M2 × 5 screws.
2. Push the switches in from above, straight. Each one clicks into the plate and into its socket. Support the socket with a finger from below.
3. **Wireless:** stick the battery into its place on the tub's floor with two strips of double-sided foam tape, 1 mm thick and in one layer: the trackball's board is close above it, and a cell swells as it ages. The end with the wires goes to the back. It must not rattle, and nothing sharp may touch it. With the switch off, lead its wires to the socket and plug it in; they have to reach while you hold the plate over the tub.
4. Lower the plate with the board into the tub.
5. Put the frame on, hold both together and turn them over. Put in the seven M3 screws, first loosely, then crosswise until they are snug.
6. Screw the knob's board to its lid, or stick the trackpad into its pocket. The trackball's board is under its cup already. The four keys' switches click into the lid and hold their board, the toggle switches hold theirs by their nuts. **On the right half the trackpad's notch points to the front,** towards you. It also fits the other way round, and then the pointer runs backwards.
7. Stick the five feet into the rings under the tub, while there is no ball that could fall out.
8. Plug the flat cable in, lay the lid in place without pinching it ([the trackball's](../plugins/modules/trackball_34/README.md#into-the-case) and the dial's take a small detour), and put in the five M2 × 6 screws. Snug is enough: the lid is only 2 mm thick.
9. Put the keycaps and the knob on, and lay the ball in. [Daily use](daily-use.md) says how it is used.

Press the plate hard at each corner: it gives about 0.2 mm, which is easier to feel than to see, and has to come back. If a corner doesn't move at all, something touches there.

## Taking it apart

1. Take the ball out, or put its carrying ring on: it falls out when the half is turned over. USB, the link cable and the battery's switch off. Take the lid off and unplug the module's flat cable; the trackball's lid comes out [the way it went in](../plugins/modules/trackball_34/README.md#into-the-case), a little to the side.
2. Turn the half over, take the seven M3 screws out, turn it back with both hands round it, and take the frame off.
3. **Wireless:** lift the plate by a few centimetres only and unplug the battery. Then take it away.

## From wired to wireless, later

Build two new half boards, and leave the wired ones as they are. The board maker sent at least five, and a wired half has 29 pins to unsolder and its 5 V jumper closed, which on a battery [must never be](#3-solder-jumpers).

- **What moves over:** the switches, the keycaps, the case, and the modules with their lids and cables.
- **What is new:** everything under *Half boards* in the `wireless` column of the [parts](../keyboards/tuple58/parts.md), pin headers, and two batteries with their tape.

Then put the wireless [firmware](firmware.md#putting-it-on) on.

## If something doesn't work

| what | look at |
|---|---|
| the LEDs are dark from one on | its joints and those of the one before it: ground at the printed corner, and no bridge |
| a slider sets the wrong volume | [push it to an end once](../plugins/modules/sliders_4/README.md#what-they-do) |
| the dial does nothing | its magnet: [the common kind doesn't work](../plugins/modules/dial_as5600/README.md#parts-to-look-out-for) |
| keys do odd things | a [toggle switch](../plugins/modules/switches_4/README.md) that is on keeps its layer on |
| the pointer moves in jumps, or hardly | [the ball's height](../plugins/modules/trackball_34/README.md#putting-it-together), and whether both tapes are off the sensor |
| a module does nothing | its flat cable: contacts to the board at both ends, straight, the bars closed. It is only looked for when the half gets its power, so take that off for a moment. Then the fuse beside the battery switch. On every board but the trackball's and the trackpad's: the 1 kΩ resistors, which [say what it is](modules.md#how-a-half-knows-its-module). A trackpad: [the order of its wires](../plugins/modules/trackpad_tps43/README.md#the-wires) |
| no drive after pressing reset twice | the cable, the reset button's joints, and whether the controller [has its firmware yet](firmware.md#putting-it-on) |
| the right half types the left half's keys | the RHS jumper is open |
| the other half is dead, wired | the 5 V jumpers, the fuse, and whether the link cable has data lines |
| the last column is dead, wireless | the COL5 jumper is open |
| the halves don't find each other, wireless | put `settings_reset` on both, then the firmware again ([ZMK's page](https://zmk.dev/docs/troubleshooting/connection-issues)) |
| nothing types, wireless | USB, or the computer's Bluetooth, has to go to the right half |
| the other half is dead, wireless | its battery and its switch: USB on the first one doesn't feed it |
| the battery doesn't charge | the switch has to be on |
| the pointer or the knob goes the wrong way | [not proven yet](firmware.md#not-proven-yet): please open an issue |

# Ordering

[Home](../README.md) › Docs › [Platform design](design.md) › Ordering

What to buy and print for a keyboard. Each keyboard has a page with everything it needs, such as [Tuple58's parts](../keyboards/tuple58/parts.md).

**Nothing has been built yet.** Until someone has, order one set, and expect to find mistakes.

Once a keyboard has a [release](https://github.com/edulpn/tuple-keyboards/releases), all the files are there: the boards' zips, the case, the tables of parts and the firmware. Until then write them yourself, in a container that brings KiCad and everything else. In this repository's folder, with [Docker](https://docs.docker.com/get-started/get-docker/) running:

```
docker build -t tuple .
docker run --rm -v "$PWD":/work tuple python3 -m tuple_kb order tuple58
docker run --rm -v "$PWD":/work tuple python3 -m tuple_kb parts tuple58
docker run --rm -v "$PWD":/work tuple python3 -m tuple_kb print tuple58
docker run --rm -v "$PWD":/work tuple python3 -m tuple_kb firmware tuple58
```

The boards, the shopping lists and the case are then in `out/tuple58/shared/`, and what differs between the builds in a folder for each.

**For other modules than a ready-made build has,** such as a knob with a screen on the left, add them to the one for the parts, as below. What it writes is then in `out/tuple58/wired-lhs-knob-oled-rhs-trackball-34/`; the boards and lids of all modules are in `shared` already, and the [firmware](firmware.md) is the same for any. What one module needs is also on the [parts page](../keyboards/tuple58/parts.md#the-other-modules).

```
docker run --rm -v "$PWD":/work tuple python3 -m tuple_kb parts tuple58 --build wired --lhs knob-oled --rhs trackball-34
```

## Boards

`order` writes one zip per board, ready to upload to a board maker:

| board | how many |
|---|---|
| half board | 2: it is the same for both halves and all builds |
| one for each module | 1 per module |

Order them with **2 layers, 1.6 mm thick**, and leave the rest as the shop has it. The case is made for that thickness. Board makers usually sell five at least, enough for two keyboards. 

**The USB-C jack's copper rings are thinner than some shops promise to make:** 0.15 mm, where JLCPCB's [limit for a part's hole](https://jlcpcb.com/capabilities/pcb-capabilities) is 0.18 mm. The jack's pins are only 0.85 mm apart, which leaves no room for more, and KiCad's own footprint for it is the same. So **ask to confirm the production files** when you order, and look that these 16 pads still have their holes, 0.4 mm wide, and don't touch each other. If the shop asks, they are meant to be so.

**Check three things on paper first,** as makers change them without telling: print the board's picture at its true size (`tuple58-half-board.kicad_pcb`, in [KiCad](https://www.kicad.org) 10: File, Print, scale 1:1), then lay on it

- **your controllers,** face up on the left half: every pin has to meet its hole, the extra ones at the end and in the middle too;
- **the trackpad,** on a print of its adapter board: its six pads have to meet the six holes;
- **the trackball's sensor,** on a print of its board: its sixteen pins have to meet the holes, and the lens has to go through the cutout.

## Electronic parts

- **From one shop:** LCSC has nearly all of it, except those below, and each part has its number there. `parts` also writes a table for each build to upload to LCSC's cart. **DigiKey and Mouser** don't carry the makers of some resistors, capacitors and connectors (UNI-ROYAL, XUNPU, JUSHUO): search there by value and size.
- **Other makes are fine** where the size and the value are the same, and shops do run out: any 100 nF capacitor in 0805, X7R, for 16 V or more will do, and any resistor in 0805 with 1 or 5 %. The exceptions have to be the part that is named, or one with the same drawing: the USB-C jack, the slide switch, the battery socket, the encoder, the sliders and the toggle switches.
- **Rare parts first,** before any board: the trackpad, the trackball's sensor, lens and ball, the knob's encoder, the sliders, and the dial's magnet. Their stock comes and goes, and without them a board is of no use. In December 2026 LCSC had none of these four:
  - **the trackpad** (`TPS43-201A-S`): DigiKey and Mouser list it too, and still had some that autumn;
  - **the trackball's sensor** (`PMW3610DM-SUDU`): from [resellers](../plugins/modules/trackball_34/README.md#the-sensors-board), with its lens;
  - **the sliders** (`PTA1543-2015CPB104`): LCSC doesn't list them, and DigiKey only those with 10 kΩ, which do for a wired keyboard. [More](../plugins/modules/sliders_4/README.md#the-board);
  - **the hotswap socket for Choc switches** (`CPG135001S30`), for the four-key module: keyboard shops have it.
- **Buy a few more** of the smallest parts. They jump.

### Controllers

Two of the same kind, from the [list of those that fit](controllers.md). **For a wired keyboard rather take one with a diode before RAW,** such as the Frood, or the Helios as it is delivered: it protects a computer if both halves are ever [on USB at once](power-and-link.md#link-between-the-halves). Test each one [as described there](controllers.md) before soldering it in.

### Trackball

The sensor, its lens and the ball come from different places: see [its page](../plugins/modules/trackball_34/README.md#the-sensors-board). Get the ball first, and [print the cup to try it in](../plugins/modules/trackball_34/README.md#printed-parts).

### Dial

Its magnet has to be [magnetised across](../plugins/modules/dial_as5600/README.md#parts-to-look-out-for), which few shops have and which can't be seen.

### Screens

The [1.3 inch screen](../plugins/modules/screen_13/README.md#the-screen) and the [touchscreen](../plugins/modules/own_controller/README.md) have no drawing to rely on. Measure them before you print their lids.

### Battery

For wireless builds: two single cells of 500 mAh with a protection circuit, at most 5.5 × 30 × 35 mm. **Sellers don't agree on the plug's polarity,** so [check it](building.md#5-battery-wireless-only) before plugging one in.

### Link cable

For wired builds: any USB-C to USB-C cable **with data lines**, up to 2 m, to link the halves. Cables sold only for charging often have none. Every build also needs one with data lines from a half to the computer, wireless ones to put the firmware on and to charge.

## Printed parts

`print` writes the [case's](case.md) eight parts, lying the way they are printed, and a page to cut the [soft foam](case.md#sound) by. There is a lid for each module: take those for your build. A module's own parts have its name.

- **A bed of at least 190 × 155 mm:** the tub and the frame are 183 × 150 mm.
- **No supports.** Four walls, or enough that the screw posts are solid.
- **ASA, ABS or PETG.** PLA softens in a hot car, and heat-set inserts hold less well in it.
- **10 to 15 % infill:** the tub's thick floor needs no more. It is also the part most likely to lift at the corners in ASA, so give it a brim.
- **Layers of 0.2 mm,** but [the trackball's bearings](../plugins/modules/trackball_34/README.md#printed-parts) in 0.1 mm.
- **Shrinkage:** ASA and ABS shrink by about 0.5 % as they cool, nearly 1 mm over the length of the tub, and the board inside doesn't. Print a bar of 100 mm first, measure it, and set the slicer's shrinkage compensation by it.
- **Not tried yet:** no part has been printed. Start with the left half's lid and frame: between them they have every kind of insert and screw, and the one has to lie in the other.

## Hardware

Metric screws and heat-set inserts, foam tape, rubber feet, and a sheet of [soft open-cell foam](case.md#sound), 6 mm thick. The parts page has the sizes, and the [build guide](building.md) the tools. For the inserts, the holes are 4.6 mm wide for M3 and 3.2 mm for M2, and the insert has to be about 0.4 mm wider than its hole to grip.

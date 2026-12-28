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

## Boards

`order` writes one zip per board, ready to upload to a board maker:

| board | how many |
|---|---|
| half board | 2: it is the same for both halves and all builds |
| one for each module | 1 per module |

Order them with **2 layers, 1.6 mm thick**, and leave the rest as the shop has it. The case is made for that thickness. Board makers usually sell five at least, enough for two keyboards.

**Check two things on paper first,** as makers change them without telling: print the board's picture at its true size (`tuple58-half-board.kicad_pcb`, in [KiCad](https://www.kicad.org) 10: File, Print, scale 1:1), then lay on it

- **your controllers,** face up on the left half: every pin has to meet its hole, the extra ones at the end and in the middle too;
- **the trackpad,** on a print of its adapter board: its six pads have to meet the six holes;
- **the trackball's sensor,** on a print of its board: its sixteen pins have to meet the holes, and the lens has to go through the cutout.

## Electronic parts

- **From one shop:** LCSC has nearly all of it, and each part has its number there. `parts` also writes a table for each build to upload to LCSC's cart. **DigiKey and Mouser** don't carry the makers of some resistors, capacitors and connectors (UNI-ROYAL, XUNPU, JUSHUO): search there by value and size.
- **Other makes are fine** where the size and the value are the same. The exceptions have to be the part that is named, or one with the same drawing: the USB-C jack, the slide switch, the battery socket and the encoder.
- **Rare parts first,** before any board: the trackpad, the trackball's sensor, lens and ball, and the knob's encoder. Their stock comes and goes, and without them a board is of no use.
- **Buy a few more** of the smallest parts. They jump.

### Controllers

Two of the same kind, from the [list of those that fit](controllers.md). **For a wired keyboard rather take one with a diode before RAW,** such as the Frood, or the Helios as it is delivered: it protects a computer if both halves are ever [on USB at once](power-and-link.md#link-between-the-halves). Test each one [as described there](controllers.md) before soldering it in.

### Trackball

The sensor, its lens and the ball come from different places: see [its page](../plugins/modules/trackball_34/README.md#the-sensors-board). Get the ball first, and [print the cup to try it in](../plugins/modules/trackball_34/README.md#printed-parts).

### Battery

For wireless builds: two single cells of 500 mAh with a protection circuit, at most 5.5 × 30 × 35 mm. **Sellers don't agree on the plug's polarity,** so [check it](building.md#5-battery-wireless-only) before plugging one in.

### Link cable

For wired builds: any USB-C to USB-C cable **with data lines**, up to 2 m, to link the halves. Cables sold only for charging often have none. Every build also needs one with data lines from a half to the computer, to put the firmware on.

## Printed parts

`print` writes the [case's](case.md) eight parts, lying the way they are printed. There is a lid for each module: take those for your build. A module's own parts have its name.

- **No supports.** Four walls, or enough that the screw posts are solid.
- **ASA, ABS or PETG.** PLA softens in a hot car, and heat-set inserts hold less well in it.
- **Layers of 0.2 mm,** but [the trackball's bearings](../plugins/modules/trackball_34/README.md#printed-parts) in 0.1 mm.
- **Shrinkage:** ASA and ABS shrink by about 0.5 % as they cool, nearly 1 mm over the length of the tub, and the board inside doesn't. Print a bar of 100 mm first, measure it, and set the slicer's shrinkage compensation by it.
- **Not tried yet:** no part has been printed. Start with the left half's lid and frame: between them they have every kind of insert and screw, and the one has to lie in the other.

## Hardware

Metric screws and heat-set inserts, foam tape and rubber feet. The parts page has the sizes. For the inserts, the holes are 4.6 mm wide for M3 and 3.2 mm for M2, and the insert has to be about 0.4 mm wider than its hole to grip.

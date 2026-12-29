# Case

[Home](../README.md) › Docs › [Platform design](design.md) › Case

Each half has its own case of four printed parts, tilted by an angle that each keyboard sets. The plate with the switches floats on foam, like in [Compose's gasket case](https://github.com/edulpn/compose-keyboards/blob/main/docs/gasket-case.md), without its bridge.

![one half taken apart](../keyboards/tuple58/images/case-apart.png)

From the desk up:

- **Tub:** the floor, raised under the keys and with a sheet of soft foam on it ([why](#sound)), the walls, a ledge for the plate's foam pads, and a frame on the floor that keeps the battery in place, open on two sides so that a thread can cut the tape under it.
- **Plate:** the switches clip into it, and the [half board](half-board.md) hangs from it on M2 screws. Its thin edge lies between foam pads, 0.8 mm free to go up or down. It ends where the lid begins; there the board lies on three foam-topped pillars instead, and a post under the lid, with foam on its end, holds it down.
- **Frame:** holds the plate down from above. Seven M3 screws come up through the tub.
- **Lid:** covers the [bay](modules.md#bays) and the controller, and carries the module. M2 screws from above, five on Tuple58, so a module can be changed without opening the rest. It lies on the frame on three sides, and a rib underneath stiffens its free edge along the keys. `USB`, `LINK` and the battery switch's `ON` are engraved into it beside their openings, and `ONE USB` under `LINK`: with the halves linked, [only one goes on USB](power-and-link.md#link-between-the-halves).

## Tent and battery

The inner side of each half is raised, by 6° on [Tuple58](../keyboards/tuple58/README.md#the-case). The space this makes under the bay takes the 500 mAh battery (up to 5.5 × 30 × 35 mm) and its plug, so the outer edge stays as low as a case without a battery.

At 0° the same battery needs a case 3 mm deeper all over; the code doesn't deepen it by itself yet, and the [check](checks.md#the-case) fails instead.

## Shape

The outline is made from the keys: a wall round them, then straight sides instead of curves, and every sharp corner cut off flat. Straightening only moves a side outwards, and a cut stops where the wall would get thinner than 2.9 mm. A step in the keys stays a step. `ROUNDING` and `CORNER` in [`sizes.py`](../tuple_kb/build/case/sizes.py) set how much is straightened and how far corners are cut. The slope along the top keeps the edge off your hands.

## Sound

A tented case is a wedge of air over a thin floor. Both ring, and that sounds hollow. So there are two remedies, one for the floor and one for the air:

- **The floor under the keys lies level with the board,** 9 mm below it, instead of flat on the desk. The wedge becomes part of the print, where the slicer fills it loosely. The thicker floor is stiffer and swings less. By itself this does nothing for the ringing air. Beside the battery the raised floor has a notch, for a module's cable and for the [thread](daily-use.md#battery) that cuts an old battery loose.
- **A 6 mm sheet of soft open-cell foam lies on it** and takes the ringing out of the air. It is one shape for both halves. `print` writes a page to [cut it by](building.md#10-case), `tuple58-foam.pdf`. Towards the low edge there is less room than the sheet is thick, and the board squeezes it a little, with about 6 N in all.

Simulated for one half, with a loosely filled print:

| | level floor and foam, against a thin floor and no foam |
|---|---|
| the floor's own swinging, 100 to 500 Hz | about 10 dB less |
| the same, 0.5 to 4 kHz | about 3 dB less |
| sound in the air at 1 to 3 kHz dies away in | 14 to 20 ms, depending on the foam |

**How long it rings without foam is not known:** that hangs on how much sound the bare plastic swallows, which we haven't measured. Guesses from low to high give 130 to 30 ms. The floor's numbers may be too good as well, as they take the infill to be a tenth as stiff as solid plastic. They don't say how loud or how good a keyboard sounds, and nobody has built one yet. Foam fits only under the keys: the battery and the module fill the space beside them.

## Openings

| opening | where | size |
|---|---|---|
| controller's USB port | back | lets the plug's body in: up to 12.35 × 6.5 mm, [the most USB-IF allows](https://www.usb.org/sites/default/files/USB_Type-C_Compliance_Document_rev_1_2.pdf) (table B-1), with 0.8 mm all round, because the plug moves with the board |
| [link jack](power-and-link.md#link-between-the-halves) | inner side | the same |
| battery switch | back | widens outwards to 15 × 10 mm. The lever's tip is 5 mm inside: a fingernail reaches it, a pen does too |
| reset button | bottom | a 2.4 mm hole with a tube that guides a paper clip |

They are the same on every build, and a wireless one leaves the link's open. They are also the same on both halves: a supported controller has its [USB port sunk into the board](controllers.md#how-it-sits-on-the-board), so turning it over hardly moves the port.

Every opening crosses the line where tub and frame meet, so neither part has a roof over it to print.

## Printing

| part | lies on | supports |
|---|---|---|
| tub | its floor | none, and 10 to 15 % infill: the thick floor needs no more |
| plate, frame, lid | their upper face | none |

`python3 -m tuple_kb print` writes them the way they lie, as STL and STEP. The rhs's parts are mirror images of the lhs's, except that each lid is made for the module on its side. The [trackball](../plugins/modules/trackball_34/README.md#printed-parts) has a few parts of its own.

**Round the lid's screws** the lid has tabs whose edge slopes by 45° all the way down to a line. They lie in grooves of the same shape in the frame, so the frame's inserts, which sit below the grooves, are printed without anything hanging in the air.

**The seam between lid and frame** opens up over its last 0.4 mm. Both faces lie on the printer's bed, where the first layers come out a little wider, and would otherwise meet there first.

## Screws and inserts

For one half:

| where | screw | insert |
|---|---|---|
| tub to frame | 7 × M3 × 12, countersunk | M3, 5 mm wide, 4 mm long |
| lid to frame | M2 × 6, countersunk, as many as the keyboard has | M2, 3 mm long, pushed in until its top is 3.6 mm below the frame's |
| board to plate | M2 × 5 with a flat underside (pan head), as many as the keyboard has | M2, 3 mm long |

A module that is screwed to its lid adds its own. Under the tub go five stick-on rubber feet, in the rings that show their places. Four near the corners would let the half tip when the long thumb key is pressed. With these it takes about 30 N, ten times a hard key press.

## Heights

What decides the case's height, from the half board's top. The parts' heights are in [`parts.py`](../tuple_kb/core/parts.py), the case's own sizes in [`sizes.py`](../tuple_kb/build/case/sizes.py).

| | mm | from |
|---|---|---|
| lid, top and underside | 11, 9 | |
| controller on a 2.5 mm pin header | 5.7 | [nice!nano](https://nicekeyboards.com/docs/nice-nano/): 3.2 mm thick, port included. [Others](https://github.com/bgkendall/keyboard_mcu_list) with a sunk port are the same |
| link jack, and the middle of its opening | 3.46, 1.88 | [GCT's drawing](https://gct.co/files/drawings/usb4085.pdf) |
| battery switch, and the middle of its lever | 3.5, 2.5 | [C&K's data sheet](https://www.littelfuse.com/assetdocs/littelfuse-ck-slide-js-series-datasheet?assetguid=aba42b08-0d2c-423b-813d-a2faa5a3bb14) |
| battery plug in its socket, below the board | 8, and 2.5 for the wires | [JST's data sheet](https://www.jst-mfg.com/product/pdf/eng/ePH.pdf) |

**Not measured on real parts yet:** where a clone's port sits in its thickness (the plug fits with the port's middle between 2.5 and 4.1 mm above the half board, and 0.8 mm to spare on both sides of that), and the hotswap sockets' and the small parts' heights, which are counted generously.

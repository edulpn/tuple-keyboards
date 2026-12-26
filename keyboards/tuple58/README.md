# Tuple58

[Home](../../README.md) › Keyboards › Tuple58

58 keys in the Lily58 layout (29 per half), a knob on the `lhs` and a trackpad on the `rhs`, MX hotswap switches and a gasket-mount case. **Status: being designed.** The half board is laid out and passes its checks. Nothing has been ordered or built yet.

![Tuple58 from the front, a knob on the left half and a trackpad on the right one](images/sketch.png)

*A sketch to judge size and position. The key positions, the controller and the bay are to scale; the case's shape is not designed yet.*

## Builds

| build | [controller](../../docs/controllers.md) | halves joined by | RGB | solder jumpers to close |
|---|---|---|---|---|
| `wired` | RP2040 with the bottom row of pins, QMK | USB-C cable | no | 5 V, and RHS on the right half |
| `wired-rgb` | the same | USB-C cable | one LED per key | the same |
| `wireless` | nice!nano v2 or SuperMini nRF52840, ZMK | Bluetooth | no | COL5 |

All three use the same [half board](../../docs/half-board.md). It uses all 30 positions of the [matrix](../../docs/half-board.md#matrix): 29 for keys and one for the knob's push button.

## The half board

![the half board as the left half uses it](images/half-board-lhs.png)

![the same board turned over, as the right half uses it](images/half-board-rhs.png)

*One board, from either side. KiCad's rendering, without parts.*

The keys, their copper and the parts around the controller are described in [Half board](../../docs/half-board.md). What is Tuple58's own is in this folder: the places in [`__init__.py`](__init__.py) and the copper around the controller in [`wires.py`](wires.py).

- **The inner thumb key** sits apart from the others, beside the bay, so it takes the free matrix position in the first column.
- **Five M2 screws** hold the board to the plate. None fits between the outer two columns, where the board hangs on its switches.

## The bay

One [bay](../../docs/modules.md#bays) per half, on the inner side. Its size takes a TPS43 trackpad (43.3 × 40.3 mm) or a 40 mm round one.

The controller and the bay both belong on the inner side, and in one line they need about 80 mm. Beside the keys there are 71 mm, so the half has to grow in one direction:

| | half, width × depth | bay centre to the 1.5u thumb key |
|---|---|---|
| **A:** controller behind the bay (chosen) | 182 × 150 mm | 63 mm |
| **B:** controller beside the bay | 203 × 142 mm | 61 mm |

Tuple58 uses A: 21 mm narrower for 8 mm more depth, with the bay about as close to the thumb. These sizes don't include the battery, its switch, the link jack or the reset button yet. The controller doesn't go under the trackpad, whose ground plane would cover the nRF52840's antenna.

![both layouts from above](images/bay-top.png)

![both layouts from the front, A above and B below](images/bay-perspective.png)

## Credits

The key layout is the [Lily58](https://github.com/kata0510/Lily58)'s, by kata0510 (MIT; see [NOTICE.md](../../NOTICE.md)).

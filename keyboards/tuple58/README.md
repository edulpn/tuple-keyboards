# Tuple58

[Home](../../README.md) › Keyboards › Tuple58

58 keys in the Lily58 layout (29 per half), a knob on the `lhs` and a trackpad or a [trackball](../../plugins/modules/trackball_34/README.md) on the `rhs`, MX hotswap switches and a gasket-mount case. **Status: designed, not built yet.** The boards, the case and the firmware pass their [checks](../../docs/checks.md).

![Tuple58 on the desk, a knob on the left half and a trackpad on the right one](images/case.png)

![the same with the trackball](../../plugins/modules/trackball_34/images/case.png)

*Drawn from the CAD model. The keycaps and the knob are simplified.*

## Builds

| build | [controller](../../docs/controllers.md) | halves joined by | RGB | solder jumpers to close |
|---|---|---|---|---|
| `wired` | RP2040 with the bottom row of pins, QMK | USB-C cable | no | 5 V, and RHS on the right half |
| `wired-rgb` | the same | USB-C cable | one LED per key | the same |
| `wireless` | nice!nano v2 or SuperMini nRF52840, ZMK | Bluetooth | no | COL5 |

These have the knob and the trackpad. `wired-trackball`, `wired-rgb-trackball` and `wireless-trackball` are the same with the trackball. **Any [module](../../docs/modules.md#the-modules) can go on either half,** except that the [touchscreen](../../plugins/modules/own_controller/README.md) needs a wired build without RGB: with `--lhs` and `--rhs` every step [makes that build](../../docs/code.md#commands). To change over later takes the other module and its lid. [The firmware stays](../../docs/modules.md#how-a-half-knows-its-module).

All of them use the same [half board](../../docs/half-board.md). It uses all 30 positions of the [matrix](../../docs/half-board.md#matrix): 29 for keys and one for the knob's push button.

## The half board

![the half board as the left half uses it](images/half-board-lhs.png)

![the same board turned over, as the right half uses it](images/half-board-rhs.png)

*One board, from either side. KiCad's rendering, without parts.*

The keys, their copper and the parts around the controller are described in [Half board](../../docs/half-board.md). What is Tuple58's own is in this folder: the places in [`__init__.py`](__init__.py) and the copper around the controller in [`wires.py`](wires.py).

- **The inner thumb key** sits apart from the others, beside the bay, so it takes the free matrix position in the first column.
- **Four M2 screws** hold the board to the plate. None fits between the outer two columns, where the board hangs on its switches.

## The bay

One [bay](../../docs/modules.md#bays) per half, on the inner side. Its size takes a TPS43 trackpad (43.3 × 40.3 mm) or a 40 mm round one.

The controller and the bay both belong on the inner side, and in one line they need about 80 mm. Beside the keys there are 71 mm, so the half has to grow in one direction:

| | half, width × depth | bay centre to the 1.5u thumb key |
|---|---|---|
| **A:** controller behind the bay (chosen) | 182 × 150 mm | 63 mm |
| **B:** controller beside the bay | 203 × 142 mm | 61 mm |

Tuple58 uses A: 21 mm narrower for 8 mm more depth, with the bay about as close to the thumb. The case as designed is 183 × 150 mm, with the battery and all openings. The controller doesn't go under the trackpad, whose ground plane would cover the nRF52840's antenna.

![both layouts from above](images/bay-top.png)

![both layouts from the front, A above and B below](images/bay-perspective.png)

## The case

The [case](../../docs/case.md) tilts each half by 6°.

![both halves from the front](images/case-front.png)

![both halves from the back, with the battery switch and the controller's USB port](images/case-back.png)

| | mm |
|---|---|
| each half, width × depth | 183 × 150 |
| height without keycaps, outer and inner side | 19 and 37 |

## Building one

[What to order](../../docs/ordering.md), [the parts](parts.md) and the [build guide](../../docs/building.md).

## The keymap

[`keymap.py`](keymap.py), the same for every build. The left thumb holds `fn`, the right one `system`; the modifiers are on the left hand. The inner thumb keys are the mouse's buttons, left on the right half and right on the left one. **Two keys do one thing when tapped and another while held:** `Enter`, and the left inner thumb key. That is so whichever modules there are, so `Enter` [doesn't repeat](../../docs/pointing.md#in-use) when it is held. The outer thumb key on the right is a second Gui, for Cmd + Space; if you need AltGr, put `RAlt` there.

![each layer, with what every key does](images/keymap.svg)

The table at the end is what the [modules](../../docs/modules.md) do, on either half: `↺` and `↻` are a knob's two ways, `⊙` is a push on it, and `↓` and `↑` a slider towards you and away from you. A toggle switch keeps its layer for as long as it is on. An empty key does what the layer below says, or nothing. `aim` has no keys of its own.

| layer | left hand | right hand | knob |
|---|---|---|---|
| `base` | letters, modifiers, space on the thumb | letters, Enter and Backspace on the thumb | volume, press to mute |
| `fn`: a ball scrolls | F-keys, mouse buttons on `F`, `D`, `S`, Alt and Gui to use with the arrows | F-keys, arrows, Home to End, media, volume, Delete, brackets, `=` and `\` | scroll, press to play |
| `scroll`, while `Enter` is held: a ball scrolls | | mouse buttons on `N`, `H` and `Y` | volume |
| `aim`, while the left inner thumb key is held: a pointer goes slowly | | | volume |
| `system`: a pointer goes slowly | Bluetooth, RGB | [how the pointer behaves](../../docs/pointing.md#making-it-yours) | screen brightness |
| `boot`, with both `fn` and `system` held | bootloader, in the lower corner | the same, and in the upper corner: forget the computer | |

## Credits

The key layout is the [Lily58](https://github.com/kata0510/Lily58)'s, by kata0510 (MIT; see [NOTICE.md](../../NOTICE.md)).

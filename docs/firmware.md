# Firmware

[Home](../README.md) › Docs › [Platform design](design.md) › Firmware

The wired builds run [QMK](https://qmk.fm), the wireless ones [ZMK](https://zmk.dev) ([why two](controllers.md)). Both are generated from the same data as the boards:

`python3 -m tuple_kb firmware tuple58`, in the [container](../CONTRIBUTING.md#before-you-open-a-pull-request)

| build | what it writes, in `out/tuple58/<build>/firmware/` | tool |
|---|---|---|
| `wired…` | a keyboard for QMK's `keyboards` folder | QMK 0.35.2 |
| `wireless…` | a ZMK module that is also a `zmk-config` folder, with a file for each half | ZMK's main at a fixed commit, as its last release is older than the way it now names the nice!nano |

[CI](../.github/workflows/checks.yml) compiles all of them on every pull request and keeps the files to put on a controller: `firmware-wired` and `firmware-wireless`, under the run's artifacts.

To compile one yourself:

- **QMK:** [set it up](https://docs.qmk.fm/newbs_getting_started) at the version above, copy the folder in `firmware/keyboards/` into its `keyboards/`, and run

  `qmk compile -kb tuple58/wired -km default`

  (or `tuple58/` and the name of another build, with `_` for `-`).
- **ZMK:** the least work is to put the `firmware` folder into a repository of its own on GitHub and let [ZMK's workflow](https://zmk.dev/docs/user-setup) build it, or to follow the `zmk` job in [our own CI](../.github/workflows/checks.yml), which runs `west build` once per half.

## The keymap

A keyboard's keymap is one file with the same names for both firmwares, such as [Tuple58's](../keyboards/tuple58/keymap.py). A key that a build has no use for, such as RGB on a wireless one, does nothing there. A layer can belong to a module, as `mouse` does to the trackball, and builds without it leave it out. The names are in [`keycodes.py`](../tuple_kb/build/firmware/keycodes.py).

To change keys without this repository: edit `keymap.c` in QMK, or use [ZMK Studio](https://zmk.dev/docs/features/studio) over USB on a wireless build, after pressing `Unlock`.

## Putting it on

1. Get a drive to appear:
   - **the first time, wired:** hold the controller's `BOOT` button while you connect it by USB. Pressing reset twice only works once QMK is on it ([QMK](https://docs.qmk.fm/platformdev_rp2040#double-tap)).
   - **the first time, wireless:** connect it by USB, then join its `RST` and `GND` pins twice, quickly, with a wire ([nice!nano](https://nicekeyboards.com/docs/nice-nano/getting-started)).
   - **later,** on a finished half: press its reset button twice, through the hole in the bottom, or its corner key on the `system` layer. On a wired keyboard that key always restarts the half that has the USB cable, so use the button for the other one.
2. Copy your build's file onto it. **Wired:** the same file on both halves, such as `tuple58_wired_default.uf2`. **Wireless:** one for each half, such as `tuple58_wireless_lhs.uf2` on the left one and `tuple58_wireless_rhs.uf2` on the right one.

Never connect both halves of a wired keyboard to USB while the link cable is in ([why](power-and-link.md#link-between-the-halves)).

## What it takes care of

- **Which half it is, wired:** the [RHS jumper](half-board.md#solder-jumpers) on a pin with its pull-up on. QMK's own function leaves the pin loose, so ours replaces it.
- **The link** runs at the 115,200 baud that the [circuit simulation](checks.md#circuit-simulation) uses.
- **LED brightness** is capped at the value that the [power budget](half-board.md#rgb) counts with, also when an earlier firmware stored a higher one.
- **The trackpad on the rhs** goes in turned by half a turn, so the firmware turns the pointer and the scrolling back. In QMK, the trackpad's reset pin is pulsed on every start: QMK's driver flips a setting that the trackpad keeps, so a second start would undo it. That driver also never lets go of a tap when USB is on the trackpad's own half, and scrolls by a whole step per count, about 45 per mm. Ours adds the missing release, and a step takes 2 mm.
- **Scrolling on the trackpad, wireless,** is slowed down to the same 2 mm. ZMK's smooth scrolling stays off: at the commit we use, it is much too fast on a computer that doesn't ask for it.
- **Trackpad gestures,** the same in both: tap for a click, two fingers for a right click or to scroll, and hold still for a moment to drag.
- **The trackball** is turned back on the rhs too. What it does, and its drivers, are on [its page](../plugins/modules/trackball_34/README.md#what-it-does). The wired link only carries the latest movement, so the half with the ball sends how far it has gone in all, and the half on USB takes the difference: nothing is lost in between.
- **The knob** needs no such change, as clockwise stays clockwise.
- **NFC pins** of the nRF52840 are set to ordinary use: two rows are on them.
- **Deep sleep:** a wireless half sleeps after 15 minutes and any key wakes it. Touching the trackpad or the ball doesn't.

## How it is made

Each [plugin](plugins.md) says what it adds to each firmware: a few settings, lines of devicetree, or C. A `$gpio1` in there becomes the pin that signal is on. [`build/firmware`](../tuple_kb/build/firmware) adds the matrix, the layout and the keymap. The [firmware check](checks.md#the-firmware) then reads the files back and compares them with the half board.

## Not proven yet

Nothing has run on a real board. To check on the first one:

- the direction of the knob, of both axes of the trackpad and of the trackball, and of scrolling;
- whether a very short tap on the trackpad ever goes missing on a wired keyboard with USB on the left half, as the halves look at different moments;
- whether 2 mm per step is a good speed for scrolling, and 0.65 s long enough for the trackball's mouse buttons;
- whether the trackball's sensor starts every time: its QMK driver has only met a [simulated one](../tests/sensor/sensor.c);
- how much the trackpad draws on a wireless half ([risk 3](roadmap.md#risks-to-settle-first)): the [ZMK driver](https://github.com/AYM1607/zmk-driver-azoteq-iqs5xx) never puts it to sleep.

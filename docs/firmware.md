# Firmware

[Home](../README.md) › Docs › [Platform design](design.md) › Firmware

The wired builds run [QMK](https://qmk.fm), the wireless ones [ZMK](https://zmk.dev) ([why two](controllers.md)). Both are generated from the same data as the boards:

`python3 -m tuple_kb firmware tuple58`, in the [container](../CONTRIBUTING.md#before-you-open-a-pull-request)

| build | what it writes, in `out/tuple58/<build>/firmware/` | tool |
|---|---|---|
| `wired`, `wired-rgb` | a keyboard for QMK's `keyboards` folder | QMK 0.35.2 |
| `wireless` | a ZMK module that is also a `zmk-config` folder, with a file for each half | ZMK's main at a fixed commit, as its last release is older than the way it now names the nice!nano |

**These three are all there are.** Each has the code for every [module](modules.md) and finds out by itself [which one it has](modules.md#how-a-half-knows-its-module), so a build with other modules, such as `wired-trackball`, writes the same files.

[CI](../.github/workflows/checks.yml) compiles them on every pull request. It keeps the files to put on a controller: `firmware-wired` and `firmware-wireless`, under the run's artifacts.

To compile one yourself:

- **QMK:** [set it up](https://docs.qmk.fm/newbs_getting_started) at the version above, copy the folder in `firmware/keyboards/` into its `keyboards/`, and run

  `qmk compile -kb tuple58/wired -km default`

  (or `tuple58/wired_rgb`).
- **ZMK:** the least work is to put the `firmware` folder into a repository of its own on GitHub and let [ZMK's workflow](https://zmk.dev/docs/user-setup) build it, which is in there already, or to follow the `zmk` job in [our own CI](../.github/workflows/checks.yml), which runs `west build` once per half.

## The keymap

A keyboard's keymap is one file with the same names for both firmwares, such as [Tuple58's](../keyboards/tuple58/keymap.py). A key that a build has no use for, such as RGB on a wireless one, does nothing there. What a [knob](../plugins/modules/knob_ec11/README.md) and [sliders](../plugins/modules/sliders_4/README.md) do is there too, the same on either half, and so are the keys of [modules](port.md#keys-on-a-module). The names are in [`keycodes.py`](../tuple_kb/build/firmware/keycodes.py).

To change keys without this repository: edit `keymap.c` in QMK, or use [ZMK Studio](https://zmk.dev/docs/features/studio) over USB on a wireless build, after pressing `Unlock`. Two layers are free there for your own. **What Studio has saved stays when you put a new firmware on,** and hides the new one's keymap: *Restore Stock Settings* in Studio brings that back.

## Putting it on

1. Get a drive to appear:
   - **the first time, wired:** hold the controller's `BOOT` button while you connect it by USB. Pressing reset twice only works once QMK is on it ([QMK](https://docs.qmk.fm/platformdev_rp2040#double-tap)).
   - **the first time, wireless:** connect it by USB, then join its `RST` and `GND` pins twice, quickly, with a wire ([nice!nano](https://nicekeyboards.com/docs/nice-nano/getting-started)).
   - **later,** on a finished half: take the ball out or put its ring on, turn the half over and press its reset button twice, through the hole in the bottom, or hold both `fn` and `system` and press its lower outer corner key. On a wired keyboard that key always restarts the half that has the USB cable, so use the button for the other one.
2. Copy your build's file onto it. **Wired:** take the link cable out before you go from one half to the other: with it in, only one of them may have USB ([why](power-and-link.md#link-between-the-halves)). The same file goes on both halves, such as `tuple58_wired_default.uf2`. **Wireless:** one for each half, such as `tuple58_wireless_lhs.uf2` on the left one and `tuple58_wireless_rhs.uf2` on the right one.

If the halves of a wireless keyboard don't find each other, or a computer doesn't, put `settings_reset.uf2` on both halves first and then their own files again. It makes them forget everything they have stored.

## What it takes care of

- **Which half it is, wired:** the [RHS jumper](half-board.md#solder-jumpers) on a pin with its pull-up on. QMK's own function leaves the pin loose, so ours replaces it.
- **The link** runs at the 115,200 baud that the [circuit simulation](checks.md#circuit-simulation) uses.
- **LED brightness** is capped at the value that the [power budget](half-board.md#rgb) counts with, also when an earlier firmware stored a higher one. With a screen in either half it is [lower](half-board.md#brightness).
- **Pointing modules** have a [page of their own](pointing.md).
- **The rhs,** where a module goes in turned by half a turn: movement and the [screen's](../plugins/modules/knob_oled/README.md) picture are turned back, and a module's keys are counted from the other end, so they still go from left to right. The knob needs nothing, as clockwise stays clockwise.
- **NFC pins** of the nRF52840 are set to ordinary use: two rows are on them.
- **Deep sleep:** a wireless half sleeps after 2 hours without a key, the knob or the pointer, but not on USB, and any key wakes it, a module's too. Turning the knob or the dial, moving a slider, touching the trackpad and moving the ball don't.

## How it is made

Each [plugin](plugins.md) says what it adds to each firmware: a few settings, lines of devicetree, or C. A `$gpio1` in there becomes the pin that signal is on. A module only describes itself: its sensor, its knob, its keys, its sliders, its screen, its [resistors](modules.md#how-a-half-knows-its-module). From all of them together comes one file, `modules.c`, and the [code that runs them](code.md#the-modules-firmware) is the same for both firmwares. [`build/firmware`](../tuple_kb/build/firmware) adds the matrix, the layout and the keymap. The [firmware check](checks.md#the-firmware) then reads the files back and compares them with the half board.

## Not proven yet

Nothing has run on a real board. To check on the first one:

- whether each module is told apart from the others every time, on each controller;
- the direction of the knob, of both axes of the trackpad and of the trackball, and of scrolling;
- which way up the [small screen](../plugins/modules/knob_oled/README.md) and the [large one](../plugins/modules/screen_13/README.md) are;
- the direction of the [dial](../plugins/modules/dial_as5600/README.md), and whether its steps and the [sliders'](../plugins/modules/sliders_4/README.md) are of a good size;
- the [touchscreen's program](own-controller.md#the-program), which no controller has run;
- whether a very short tap on the trackpad ever goes missing on a wired keyboard with USB on the left half, as the halves look at different moments;
- whether the speeds that a [pointing module](pointing.md) starts with are good ones;
- whether the sensors start every time: their drivers have only met [simulated](../tests/modules/ball.c) ones;
- how much the trackpad draws on a wireless half ([risk 3](roadmap.md#risks-to-settle-first)): it saves power by itself, and nothing puts it to sleep.

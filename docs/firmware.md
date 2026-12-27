# Firmware

[Home](../README.md) › Docs › [Platform design](design.md) › Firmware

The wired builds run [QMK](https://qmk.fm), the wireless ones [ZMK](https://zmk.dev) ([why two](controllers.md)). Both are generated from the same data as the boards:

`python3 -m tuple_kb firmware tuple58`, in the [container](../CONTRIBUTING.md#before-you-open-a-pull-request)

| build | what it writes, in `out/tuple58/<build>/firmware/` | tool |
|---|---|---|
| `wired…` | a keyboard for QMK's `keyboards` folder | QMK 0.35.2 |
| `wireless…` | a ZMK module that is also a `zmk-config` folder, with a file for each half | ZMK's main at a fixed commit, as its last release is older than the way it now names the nice!nano |

[CI](../.github/workflows/checks.yml) compiles all of them on every pull request and keeps the files to put on a controller: `firmware-wired` and `firmware-wireless`, under the run's artifacts. GitHub only gives them to those who are logged in, and deletes them after a while.

To compile one yourself:

- **QMK:** [set it up](https://docs.qmk.fm/newbs_getting_started) at the version above, copy the folder in `firmware/keyboards/` into its `keyboards/`, and run

  `qmk compile -kb tuple58/wired -km default`

  (or `tuple58/` and the name of another build, with `_` for `-`).
- **ZMK:** the least work is to put what is in the `firmware` folder, the hidden `.github` too, into a repository of its own on GitHub. It brings [ZMK's workflow](https://zmk.dev/docs/user-setup), which builds both halves and `settings_reset`. Its files may have other names than those below: look for `lhs` and `rhs` in them. Or follow the `zmk` job in [our own CI](../.github/workflows/checks.yml), which runs `west build` once per half.

## The keymap

A keyboard's keymap is one file with the same names for both firmwares, such as [Tuple58's](../keyboards/tuple58/keymap.py). A key that a build has no use for, such as RGB on a wireless one, does nothing there. Every keyboard has the layers `base`, `fn` and `system`, which a cartridge can count on, and may have more. The names are in [`keycodes.py`](../tuple_kb/build/firmware/keycodes.py).

To change keys without this repository: edit `keymap.c` in QMK, or use [ZMK Studio](https://zmk.dev/docs/features/studio) over USB on a wireless build, after pressing `Unlock`: on Tuple58 that is `system` and Tab. **What you save in ZMK Studio stays in the keyboard and wins over the keymap of any firmware you put on later,** until you choose *Restore Stock Settings* there.

## Cartridges

A module that carries a memory chip with its [description](module-description.md) is a cartridge. The firmware has no module compiled in: a wired, a wired RGB and a wireless build each work with every cartridge.

- **While the keyboard is on,** a wired half looks for a cartridge every 0.1 s, a wireless one every 0.5 s, every 2 s when it is idle, and not at all in deep sleep. For 10 s after one was taken out it looks every 0.1 s. It looks again when it wakes. A wired half goes on looking while the computer sleeps, and forgets what was turned or moved in that time.
- **What it finds** is read into memory and checked. Only then are the lines set up, so a chip that is blank, damaged or half written leaves the cartridge off. Until then, and without a cartridge, every line of the cartridge is an input that nothing drives.
- **Taking it out** releases its keys and stops its pointer at the next look. A cartridge of another kind may follow at once.
- **Its keys and knobs** have places of their own in the keymap: 6 × 5 keys, a push button and three knobs per half. They hold a key called `CARTRIDGE` in QMK and `&cart` in ZMK, which stands for what the description says. Any other key put there wins, also with ZMK Studio, where a knob can't be changed.
- **A key that is held** while its cartridge is taken out does its release as the key that it was.
- **One half** does all the typing, the one with the USB cable or, without wires, the lhs. So the other one sends it the description: over the link in QMK, over Bluetooth in ZMK. That takes well under a second. Keys pressed before that do nothing.
- **Writing a description** goes over a USB serial port of the half that the cartridge is in: [how](module-description.md#writing-it-to-the-chip). A wireless rhs has that port too, and nothing else on USB: it still types over Bluetooth. Without a cable USB stays off, so it costs no battery and the half goes to sleep as before.

**On a battery,** a look takes about half a millisecond of the controller being awake. At 5 mA that is 5 µA on average in use and about 1 µA when idle, which is estimated and not measured. A knob rests with both contacts closed at every second click. Through its own 100 kΩ pull-ups that takes 66 µA until the half sleeps; the controller's would take about 0.5 mA.

## Putting it on

1. Get a drive to appear:
   - **the first time, wired:** hold the controller's `BOOT` button while you connect it by USB. Pressing reset twice only works once QMK is on it ([QMK](https://docs.qmk.fm/platformdev_rp2040#double-tap)).
   - **the first time, wireless:** connect it by USB, then join its `RST` and `GND` pins twice, quickly, with a wire ([nice!nano](https://nicekeyboards.com/docs/nice-nano/getting-started)).
   - **later,** on a finished half: press its reset button twice, through the hole in the bottom, or hold both `fn` and `system` and press its lower outer corner key. On a wired keyboard that key always restarts the half that has the USB cable, so use the button for the other one.
2. Copy your build's file onto it. **Wired:** the same file on both halves, such as `tuple58_wired_default.uf2`. **Wireless:** one for each half, such as `tuple58_wireless_lhs.uf2` on the left one and `tuple58_wireless_rhs.uf2` on the right one.

Never connect both halves of a wired keyboard to USB while the link cable is in ([why](power-and-link.md#link-between-the-halves)).

## What it takes care of

- **Which half it is, wired:** the [RHS jumper](half-board.md#solder-jumpers) on a pin with its pull-up on. QMK's own function leaves the pin loose, so ours replaces it.
- **The link** runs at the 115,200 baud that the [circuit simulation](checks.md#circuit-simulation) uses.
- **LED brightness** is capped at the value that the [power budget](half-board.md#rgb) counts with, also when an earlier firmware stored a higher one.
- **On the rhs a cartridge's board is turned** by half a turn, so the firmware turns its keys and its pointer back. A knob needs no such change, as clockwise stays clockwise.
- **A knob's step counts after 50 ms,** once the cartridge's chip has answered again. The contacts of a knob that is lifted out open one after the other, which looks like a turn.
- **Typing isn't pointing:** within 0.2 s of a key that writes something, which a turn of a knob isn't, the trackpad and the ball move and click nothing, as the hand may only have brushed them.
- **Mouse buttons** are ordinary keys of the [keymap](#the-keymap), always in the same place. While one is held nothing scrolls, so `fn` and a button can drag. If the link or Bluetooth breaks off meanwhile, the button is let go.
- **Trackpad gestures:** tap for a click, two fingers for a right click or to scroll. A step of scrolling takes 2 mm. Holding still for a moment to drag is off, as a finger that only rests would do it too: [`holds`](module-description.md#sensors) turns it on.
- **The ball scrolls straight:** nobody rolls it exactly up or across, so only the way it mostly goes counts, or both when it goes about as far in each.
- **A trackball that is lifted out doesn't throw the pointer.** Its contacts open one after the other, so a movement only counts if the sensor still says its name right after it.
- **Scrolling goes the way of a mouse wheel,** on the trackpad and with the ball: towards you is down the page. Computers can turn that round, and on a Mac it is so from the start: *Natural scrolling*, in the settings for the mouse, makes the page follow the fingers.
- **Nothing gets lost on the wired link:** it only carries the latest movement, so a half sends how far its pointer has gone in all, and the half on USB takes the difference.
- **An I2C bus that hangs** doesn't hold up the keys. Both halves have the controller's pull-ups on, so that the bus rests without a cartridge, and give up after a few milliseconds.
- **NFC pins** of the nRF52840 are set to ordinary use: two rows are on them.
- **Deep sleep:** a wireless half sleeps after 2 hours without a key, and any of its own keys wakes it, a cartridge's included. It lets go of all the cartridge's other lines first, as its 3.3 V goes off. The other half's don't, and neither does touching the trackpad or the ball. The left one talks to the computer, so after a long break press a key on each.

## How it is made

[`build/firmware`](../tuple_kb/build/firmware) writes the matrix, the layout and the keymap, and copies the C code that runs a cartridge:

| in [`cartridge/`](../tuple_kb/build/firmware/cartridge) | |
|---|---|
| [`core/`](../tuple_kb/build/firmware/cartridge/core) | reads and checks the chip, runs the sensors and the knobs. The same for both firmwares, and it only needs the few functions in [`port.h`](../tuple_kb/build/firmware/cartridge/core/port.h) |
| [`qmk/`](../tuple_kb/build/firmware/cartridge/qmk) | those functions for QMK, its matrix, encoder and pointing drivers, and what goes over the link |
| [`zmk/`](../tuple_kb/build/firmware/cartridge/zmk) | the same for ZMK, as a module with devicetree bindings. ZMK fixes its hardware when it is compiled, so the most that a cartridge can have is declared there, and the code fills it in |

Each other [plugin](plugins.md) says what it adds to each firmware: a few settings, lines of devicetree, or C. A `$gpio1` in there becomes the pin that signal is on. The [firmware check](checks.md#the-firmware) then reads the files back and compares them with the half board.

## Not proven yet

Nothing has run on a real board. To check on the first one:

- the direction of the knob, of both axes of the trackpad and of the trackball, and of scrolling;
- whether 2 mm per step is a good speed for scrolling, and 0.2 s the right pause for the pointer after a key;
- whether the sensors start every time, also when a cartridge goes in slowly or crooked: they have only met [simulated ones](../tests/cartridge);
- whether a wireless half wakes up properly after 5, 20 and 60 seconds of deep sleep, with each cartridge: its supply falls slowly, and a chip that only half lost its power may not start again;
- how much the trackpad draws on a wireless half ([risk 3](roadmap.md#risks-to-settle-first)), and what looking for a cartridge costs there.

# Pointing modules

[Home](../README.md) › Docs › [Modules](modules.md) › Pointing modules

A ball, a pad or a scroll dial in the [bay](modules.md#bays), on either half or on both. They all behave the same, by cable and over Bluetooth, because both [firmwares](firmware.md) run the same code. No layer comes and goes with the pointer: the keys always do what they did.

## In use

| | |
|---|---|
| move | the pointer moves |
| hold `Enter` or `fn` and move the [ball](../plugins/modules/trackball_34/README.md) | it scrolls, one step per 2 mm, from the moment that the key goes down. If the ball rolls nearly straight, it scrolls straight |
| hold the left half's inner thumb key, or `system`, and move | the pointer goes a third as fast, for small targets |
| tap the two inner thumb keys | left click on the right half's, right click on the left half's |
| hold `Enter` and press `N` or `H` | right click, `Y` a middle click: so the hand on the ball can do everything by itself |
| hold `fn` and press `F`, `D` or `S` | left, right and middle click, for the left hand |
| turn the [dial](../plugins/modules/dial_as5600/README.md) | it scrolls, whatever is held |
| on the [trackpad](../plugins/modules/trackpad_tps43/README.md) | tap for a click, tap with two fingers for a right click, move two fingers to scroll |

- **While you type it keeps still:** for 0.2 s after a key the pointer doesn't move, as the hand may only have brushed it. Modifiers and mouse buttons don't count as typing.
- **Enter stays Enter** if you let go of it within 0.4 s, unless the ball has scrolled meanwhile. Held longer, it only scrolls and sends nothing, and it doesn't repeat. If you type fast, let go of `Enter` before the next key: a key that is pressed and let go of while it is still down counts as pressed with it, so no `Enter` is sent, and `N`, `H` and `Y` click.
- **While a mouse button is held it moves,** also with `fn` held, so things can be dragged. If you press `N`, `H` or `Y` less than 0.4 s after `Enter`, the button goes down when those are over, and the pointer then catches up.

## Making it yours

Hold `system` and press a key under the right hand. It changes the module that you moved last. The ball and the pad each keep their own settings, on each half:

| key | |
|---|---|
| `I`, `K` | the pointer goes faster, slower |
| `L`, `J` | scrolling goes faster, slower |
| `U`, `O` | turns "up" to the left, to the right, by 5° a time, for scrolling too. A half stands at an angle on the desk, and so does your hand |
| `P` | scrolls the other way round |
| `;` | the pointer no longer keeps still while you type, for games. Press it again to go back |
| `-` | everything as it was |

Three steps double the speed or halve it, between a quarter and four times. The angle goes up to 60° either way. The keyboard keeps it all when it is unplugged. On a wired one, the half with the USB cable keeps it: if you change the cable to the other half, set it there too.

If the computer has a pointer speed of its own, set that first and leave the rest to the keys. macOS and Windows also speed up quick movements by themselves, so the keyboard doesn't.

These are ordinary keys in the [keymap](firmware.md#the-keymap), named `PtrFaster` and so on, and ZMK Studio lists them under `Pointer`.

## Which half talks to the computer

By cable, the one with the USB cable. Over Bluetooth, **always the right one**, whichever modules there are: ZMK fixes it when the firmware is made. That half's battery lasts less long, and it is the one to connect by USB for typing over a cable.

So on a wireless keyboard the right half is the better one for a pointing module. On the left one its movements go through the air twice, first to the other half and then to the computer, which takes a few thousandths of a second more.

## How it works

The code is among that of [all modules](code.md#the-modules-firmware), in [`build/firmware/modules`](../tuple_kb/build/firmware/modules):

- **`core`** knows neither firmware. Each sensor has a driver there, and the one that [answers](modules.md#how-a-half-knows-its-module) is used. `pointer.c` adds up how far a module has gone, on its own half; `use.c` turns that into movement, scrolling and clicks on the half that talks to the computer; `tuning.c` has what the keys change.
- **`qmk`** and **`zmk`** connect it to the pins, to the link between the halves, and to the computer.
- **`modules.c`** is written by the generator, from what each module's [plugin](plugins.md) says about it: `Pointer` in [`core/firmware.py`](../tuple_kb/core/firmware.py).

What matters for how it feels:

- **The sensor stays awake.** The trackball's would doze off an eighth of a second after the ball stops, and be late for the next movement. By cable it never rests. On battery it does so after 8 s, in three stages: it still looks every 20 ms for more than a minute, then every 40 ms, and after ten minutes every 100 ms. So the first movement never comes more than 0.1 s late.
- **Little is lost between the halves.** The wired link only carries the latest report, so a half sends how far its module has gone in all, and the other one takes the difference: a report that goes missing costs nothing. Over Bluetooth it sends what has changed, and keeps that until the radio takes it. Only what is on its way when the connection breaks is lost.
- **Slow movements are smooth.** The ball is read at 1600 counts per inch, twice as finely as the pointer moves, and what is left over from one report counts in the next.
- **A held key works at once.** Both firmwares take up to 0.4 s to tell a held `Enter` from a tapped one. The pointer doesn't wait for that, or a quick scroll would first push it out of the window. Only when a mouse button goes down meanwhile does it wait, to see whether you drag. Nor does a click with another key: once `N` has been tapped while `Enter` is down, `Enter` counts as held.
- **A button can be held** on either half for as long as one likes. The half without the computer says again every 200 ms that it is down, and if that stops for a second, the other one lets go of it.
- **A button doesn't stick.** While the radio is busy, the wireless half that talks to the computer adds up movement and only passes it on once the last of it has gone, so that there is room for the end of a click. With a pointer on both halves, the other one keeps half a second of movement.
- **A sensor that fails for a moment** is found and set up again: the trackball's within 2 s, or 5 s on battery. The trackpad watches itself, and says so when it has started anew. After half a minute without a key a wireless half only looks at either when something moves or a key is pressed.

A [test](../tests/test_modules.py) runs all of `core` on a computer, with a [simulated sensor](../tests/modules/ball.c) that stops at anything the real one wouldn't put up with, a simulated [trackpad](../tests/modules/pad.c), two halves under QMK, and each half under ZMK. What only a real module can show is under [not proven yet](firmware.md#not-proven-yet).

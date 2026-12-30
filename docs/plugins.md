# Plugins

[Home](../README.md) › Docs › Plugins

Controllers, switches, lighting, links, batteries and modules are all plugins: a folder with a description of what the thing is and needs. Adding the folder is all it takes.

## The plugins

| kind | plugin | id |
|---|---|---|
| controllers | [RP2040 Community Edition board with the bottom row](../plugins/controllers/rp2040_ce/README.md) | `rp2040-ce` |
| controllers | [nice!nano v2, or its clone SuperMini nRF52840](../plugins/controllers/nice_nano/README.md) | `nice-nano` |
| matrices | [5 rows by 6 columns, straight to the controller](../plugins/matrices/direct_5x6/README.md) | `direct-5x6` |
| switches | [MX switches in hotswap sockets](../plugins/switches/mx_hotswap/README.md) | `mx-hotswap` |
| lighting | [One SK6812 MINI-E per key](../plugins/lighting/sk6812_mini_e/README.md) | `sk6812-mini-e` |
| links | [A USB-C cable: 5 V, ground, TX and RX](../plugins/links/usb_c/README.md) | `usb-c` |
| links | [Bluetooth, no cable](../plugins/links/ble/README.md) | `ble` |
| power | [One 500 mAh lithium battery per half](../plugins/power/lipo_500/README.md) | `lipo-500` |
| modules | [Azoteq TPS43 trackpad](../plugins/modules/trackpad_tps43/README.md) | `trackpad-tps43` |
| modules | [34 mm trackball](../plugins/modules/trackball_34/README.md) | `trackball-34` |
| modules | [Rotary knob with a push button (EC11)](../plugins/modules/knob_ec11/README.md) | `knob-ec11` |
| modules | [Rotary knob with a small screen (EC11, 0.91 inch OLED)](../plugins/modules/knob_oled/README.md) | `knob-oled` |
| modules | [Four low-profile keys (Choc)](../plugins/modules/keys_choc4/README.md) | `keys-choc4` |
| modules | [Four toggle switches](../plugins/modules/switches_4/README.md) | `switches-4` |
| modules | [Four sliders (Bourns PTA1543)](../plugins/modules/sliders_4/README.md) | `sliders-4` |
| modules | [Scroll dial on a ball bearing](../plugins/modules/dial_as5600/README.md) | `dial-as5600` |
| modules | [Screen (1.3 inch OLED)](../plugins/modules/screen_13/README.md) | `screen-13` |
| modules | [Module with its own controller (round touchscreen)](../plugins/modules/own_controller/README.md) | `own-controller` |

## Writing one

1. Copy [`plugins/_template`](../plugins/_template/README.md) to `plugins/modules/<your_module>`, or to the folder of another kind.
2. Change `__init__.py`. The `id` is the folder's name with `-` for `_`.
3. Write its `README.md`. The heading holds the plugin's title, and the line under it says where the page is, one folder deeper than in the template. Add the page to the table above.
4. Run `python3 -m pytest`. Every plugin gets the standard checks in `tests/test_plugins.py`.
5. For a module: give the half a way to [know it](modules.md#how-a-half-knows-its-module). One with a [controller of its own](own-controller.md) needs no code here at all: it takes the `own-controller` plugin's place, with another lid. Any other needs a chip on I2C with an address that is still free, and a [driver](pointing.md#how-it-works) for it. Call each resistor `strap-miso` or `strap-cs`, with one end on that line and the other on `GND` or, for MISO only, `3V3`. The ball's and the pad's sensors are asked without resistors, so a module with one of them can't have a knob, keys or a screen as well.
6. Try it in a build: `python3 -m tuple_kb check <keyboard> --build <name> --rhs <your-module>`. Name it in the keyboard to give it a build of its own.

## The fields

| field | what it says |
|---|---|
| `firmware` | which of `qmk` and `zmk` it works with, and [what it adds there](firmware.md#how-it-is-made). A controller names exactly one: that is the build's firmware |
| `items` | what else to buy for it: a cable, screws, a battery |
| `encoder` | a module's knob: its two signals, and its pulses and detents per turn. One firmware serves every module, so all knobs are on GPIO1 and GPIO2 |
| `pointer` | what moves the pointer on a module: its [sensor](pointing.md#how-it-works), how it is turned, its speeds, and the layers in which it scrolls or slows down |
| `screen` | a module's display: its size. An SSD1306 or an SH1106 at address 0x3C |
| `sliders` | how many a module has, up to four, on an ADS1115 at 0x48. What they do is in the keyboard's keymap |
| `chip_keys` | how many keys a module's [own controller](own-controller.md) tells of |
| `keys`, `keymap` | a module's [keys](port.md#keys-on-a-module), each with its line and its place, and what they do in each layer unless the keyboard's keymap says it |
| `needs.signals` | the signals it uses, from `tuple_kb/core/signals.py`. I2C and SPI lines, the rows and the LED data can be shared, any other belongs to one plugin per half. A push button on the [port's own position](port.md#keys-on-a-module) needs `*BUTTON`, from `tuple_kb/core/firmware.py` |
| `needs.fast` | those of its signals that change faster than 10 kHz. Some pins of the nRF52840 can't |
| `needs.current_ma` | the most it draws from each rail (`3V3`, `5V`; a module has `RAW` instead of `5V`), per half |
| `needs.key_current_ma` | the same, for something fitted at every key |
| `needs.i2c` | its I2C addresses |
| `needs.features` | what another plugin has to provide, such as `battery` |
| `provides` | what others can use: pins (a controller's, by hole: see `tuple_kb/core/signals.py`), rails and features (controllers, batteries), the matrix size, the key pitch |
| `parts` | what it puts on the half board: a place, and a part from [`parts.py`](../tuple_kb/core/parts.py), which also has its order numbers. The same place needs the same footprint in every build |
| `outline` | a module's shape in mm about its centre, which has to fit its bay |
| `carrier` | a module's [own board](modules.md#a-modules-own-board), if it has one: outline, parts, wires, prints. Its parts called `strap-…` are the resistors that say [which module it is](modules.md#how-a-half-knows-its-module) |
| `body` | what a module adds to its lid and cuts out of it, its inserts, the room it takes under the lid, its cable's way where that isn't straight, and its own printed parts |

A plugin imports `tuple_kb.core` only, and shapely if its shapes need it. A large one can be split over files in its own folder, as the [trackball](../plugins/modules/trackball_34) is.

## What stops a build

`resolve` reports everything that is wrong at once, naming the plugins involved. The rules are the `Rule` list in `tuple_kb/core/resolver.py`, and `tests/test_resolver.py` has a design that breaks each one.

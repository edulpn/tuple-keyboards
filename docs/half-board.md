# Half board

[Home](../README.md) › Docs › [Platform design](design.md) › Half board

One reversible board per keyboard, the same for both halves and for every build. The `rhs` is the `lhs` flipped over, with its parts on the other face. It carries the [controller](controllers.md), the keys, the [module connector](modules.md#connector), the [link jack](power-and-link.md#link-between-the-halves) and the [battery socket](power-and-link.md#battery); a build fits only the parts it needs.

## Both ways up

The controller, the LEDs' light, the keys, the USB-C jack, the battery switch and the module connector face up on both halves. The small parts, the hotswap sockets, the battery socket and the reset button go on the underside. Flipping the board swaps its faces and mirrors the holes, so each part needs a pattern that works from both sides:

| part | how |
|---|---|
| [controller](controllers.md#how-it-sits-on-the-board) | face up on the `lhs`, face down on the `rhs`: every pin meets the same net |
| hotswap sockets, LEDs, LED buffer | pads on both faces |
| [module connector](modules.md#connector) | one footprint per face, each with the [port's](port.md) order as seen from that face |
| [link jack](power-and-link.md#why-usb-c) | one set of holes: the USB-C jack's pattern is its own mirror image, with the two data lines swapped |
| [battery socket](power-and-link.md#battery) | three holes, `+ − +`: the socket goes in the pair marked on the face it sits on, the underside. In a plain two-hole footprint the battery would be reversed on one half. In the wrong pair it is reversed too, so check with a meter before the controller goes in |
| battery switch | works either way round. The lever joins the middle contact to [the end it points to](https://www.littelfuse.com/assetdocs/littelfuse-ck-slide-js-series-datasheet?assetguid=aba42b08-0d2c-423b-813d-a2faa5a3bb14), so on is towards the keys on both halves. Both faces have `ON` on that side |
| diodes, resistors, capacitors, fuses | pads on both faces, joined through the board |
| reset button | works either way round |

The [board check](checks.md#the-board) puts every part on both halves and compares what each contact touches with what the circuit needs, battery polarity included.

What goes in one way round only is marked on both faces: a stripe at each diode's cathode, a corner at each LED's ground pad, a short line at the LED buffer's pin 1, and the battery socket's outline with `+` and `-`. The solder jumpers and the parts that look alike have their name or value beside them.

## What is printed on it

Besides the labels for the parts, both faces carry the keyboard's name and:

- **Which side is up:** `lhs → switches on this side` and `rhs → sockets on this side` on one face, and the two swapped on the other. A [check](checks.md#the-board) compares that with where the parts go.
- **A keyboard is a pair of halves,** in three languages. Swift is on the `lhs`'s upper face, Kotlin on the `rhs`'s:

  | | |
  |---|---|
  | Swift | `typealias Keyboard = (lhs: Half, rhs: Half)` |
  | Kotlin | `fun keyboard(lhs: Half, rhs: Half) = lhs to rhs` |
  | Haskell, on both | `(,) <$> lhs <*> rhs` |

- **Credit:** the maker, the revision and the year, and whose key layout it is.
- **The empty tuple,** `()`, as a pattern: a grid of them, without those that would meet something else.
- **The logo** in bare copper.

The words are in the keyboard's own file, [`keyboards/tuple58`](../keyboards/tuple58/__init__.py). The pattern places itself, in [`art.py`](../tuple_kb/build/art.py).

## The opening

Under the [bay](modules.md#bays) the board has a round opening, in which the [trackball](../plugins/modules/trackball_34/README.md) sits. The other modules lie above it. The rows and columns that pass there go round it.

## Copper

All of it is laid by hand, as code; there is no autorouter. That keeps the board the same every time it is generated, and a change shows its result in seconds.

- **One pattern for every key,** turned with the key: the switch, its diode, the LED and its capacitor.
- **A grid joins the keys.** Face F carries what runs sideways, the rows and each column's way to the controller. Face B carries what runs along the columns: the columns themselves, 5 V and the LEDs' data. So the two only meet at vias.
- **The keyboard's own lines** are around the controller: link, battery, LED buffer, module connector, and the keys outside the grid.
- **Ground** fills both faces, except under the nRF52840's antenna and round the screws.

The LEDs' data runs down one column after the other, starting beside the controller.

## Screws

M2 screws hold the board to the plate, each with 2.3 mm round its centre free of copper and parts. The rest of the hold comes from the switches, which clip into the plate and plug into the sockets.

## Matrix

- **5 rows × 6 columns per half**, 30 positions, wired straight to the [controller's pins](controllers.md#pins). ZMK scans it with its standard matrix code. QMK uses [a scanner of ours](code.md#the-modules-firmware), which adds the module's keys to it.
- One diode per key (1N4148W, SOD-123), current from column to row (`COL2ROW`). That makes the rows the inputs, so the nRF52840's two [NFC pins](controllers.md#pins) rest at the same level. Any key can wake a [sleeping](https://zmk.dev/docs/features/low-power-states) wireless half: ZMK holds every column active while it waits. Waking from deep sleep also needs the matrix marked as a `wakeup-source`, which the generated firmware does.
- The electrical matrix is separate from the key layout: a keyboard maps each key to a position, and the mapping follows what routes well.
- **One position is a module's:** row 4, column 1 is on the [module port](port.md#keys-on-a-module), for a push button.
- A keyboard with more positions per half would need a matrix plugin of another kind, such as one with a shift register.

## Solder jumpers

All of them are open as delivered. What to close depends on the build:

| jumper | what it joins | closed when | if it is set wrongly |
|---|---|---|---|
| 5 V | the controller's RAW pin to the [5 V line](power-and-link.md#5-v) | the build is wired | **closed on a wireless build it is dangerous:** the battery reaches the LED supply and the link jack, and a cable would join both batteries. Open on a wired build, the other half has no power |
| COL5 | the last column to D8 | the build is wireless | open on a wireless build, that column is dead. Closed on a wired build with LEDs, its keys misread |
| RHS | the [side pin](#which-half-is-which) to ground | the build is wired and this is the `rhs` | the half acts as the other one |
| BYPASS | LED data past the missing LEDs, to the [module port](port.md#lights-on-a-module) | the build is wired, without LEDs, and the half's module has lights | **dangerous with LEDs fitted:** the last one's 5 V output reaches a 3.3 V pin of the controller. On a wireless build it puts COL5 on the module's LED data |
| LINK | the link's TX pin to the module port's LED data | the build is wireless and the half's module has lights | on a wired build the halves lose each other. **With LEDs fitted it is dangerous as well:** the last one's 5 V output reaches the link's pins of both controllers |

`python3 -m tuple_kb resolve <keyboard>` lists the ones to close on each half.

## Which half is which

Both boards are the same, and the firmware has to know its side: the key map is mirrored, and each half has its own module.

- **Wired, QMK:** the controller's bottom 5 pin (GP16). The RHS jumper joins it to ground on the right half, and on the left half the pin's internal pull-up holds it high. QMK's own [`SPLIT_HAND_PIN`](https://docs.qmk.fm/features/split_keyboard) reads the pin with no pull-up, so the generated firmware replaces that function (`is_keyboard_left_impl()`) with one that turns the pull-up on first. Both halves take the same firmware file.
- **Wireless, ZMK:** one firmware file [per half](https://zmk.dev/docs/features/split-keyboards), so no pin is needed.

## Reset button

A through-hole button on the underside joins the controller's RST pin to ground. A paper clip reaches it through a hole in the bottom of the case. The controller's own buttons can't: on the `rhs` it is face down. Pressing it twice starts the bootloader, on the nice!nano [as delivered](https://nicekeyboards.com/docs/nice-nano/getting-started), and on the RP2040 because the generated firmware switches on QMK's [double-tap reset](https://docs.qmk.fm/platformdev_rp2040).

## Switches

- **MX hotswap** first.
- **Choc** later, for a thin version: a second reversible board from the same code, with its own holes, plate and case height. The switch interface carries the key pitch, holes, plate thickness and height from the start, so nothing else assumes MX.

## RGB

- One SK6812 MINI-E per key, reverse mounted in a cutout, with pads on both faces, using the footprint of [Compose's RGB boards](https://github.com/edulpn/compose-keyboards/blob/main/docs/half-boards-rev2.md#rgb-boards). Hand-solderable, and optional. That footprint has not been built yet, and the build guide says so until someone reports a working board.
- **Wired builds only.** The LEDs run from the [5 V line](power-and-link.md#5-v), which a wireless build doesn't have. Feeding them from the battery instead is no option. Each LED draws [1 mA even when dark](https://cdn-shop.adafruit.com/product-files/4960/4960_SK6812MINI-E_REV02_EN.pdf), and 29 of them would empty a 500 mAh battery in about 17 hours. The [resolver](code.md#the-resolver) refuses RGB with a wireless controller.
- **A 100 nF capacitor** beside each LED.
- **Another 100 nF** beside the LED buffer.
- **A buffer lifts the data to the LEDs' level.** They read a one from 0.7 of their supply, up to 3.85 V, and the controller gives 3.2 V. The buffer is one small chip, an [SN74LV1T34](https://www.ti.com/lit/ds/symlink/sn74lv1t34.pdf) in a five-pin SOT-23. It reads 3.3 V logic and runs from the LEDs' own supply, however low that is.
- **A diode in the LED supply** would bring the data and the supply together without a chip, and there is no room for it: at the brightness cap the far half's last LED gets about 3.73 V in the worst case, 3.71 V with the [modules](#brightness) that draw the most, and needs [3.7 V](https://cdn-shop.adafruit.com/product-files/4960/4960_SK6812MINI-E_REV02_EN.pdf). Some [controllers](controllers.md) already have a diode of their own between USB and RAW, which that figure includes. The [circuit simulation](checks.md#circuit-simulation) checks both figures.

### Brightness

One USB port feeds both halves, and the cables and fuses on the way take their share of the voltage. So the firmware caps the LEDs, counted with every one of them white:

| modules | at most, of 255 | why |
|---|---|---|
| up to 8 mA each: knob, ball, pad, keys, sliders, dial, switches | 20 | the far half's last LED still gets its 3.7 V, and the keyboard stays inside USB's 500 mA |
| one that draws more, in either half: a [screen](modules.md#the-modules), lights, or [a controller of its own](own-controller.md) | 12 | what it draws is missing at the LEDs, and less room is left for [plugging in a half](power-and-link.md#link-between-the-halves) |
| the [touchscreen](../plugins/modules/own_controller/README.md) | not together with RGB | the last LED would get 3.65 V at most, even with every LED dark |

**Nothing has to be set for that.** Each half knows [which module it has](modules.md#how-a-half-knows-its-module), and the halves tell each other twice a second. Until they have, and as long as a module can't be recognised, both keep to the lower one. The brightness that you choose stays stored, and comes back with another module.

# Module descriptions

[Home](../README.md) › Docs › [Platform design](design.md) › Module descriptions

Every cartridge carries a small memory chip that says what is on it. The [firmware](firmware.md#cartridges) reads the chip and sets itself up. A new module made of the parts below needs a new description and no new firmware.

**Status: only simulated.** Every module's board has the chip, and none has been built yet.

## An example

Nine keys, one of them for a layer, a knob, and a push button:

```toml
name = "Number pad"
button = true

[keys]
columns = ["GPIO1", "GPIO2", "SCLK"]
rows = ["ROW0", "ROW1", "ROW2"]

[[knobs]]
lines = ["MOSI", "MISO"]
pulses = 24
detents = 24

[layers.base]
keys = "7 8 9  4 5 6  1 2 @fn"
button = "Mute"
knobs = [["VolDown", "VolUp"]]

[layers.fn]
keys = "Home Up PgUp  Left ___ Right  End Down ___"
```

The ones of today's modules: [knob](../plugins/modules/knob_ec11/cartridge.toml), [trackpad](../plugins/modules/trackpad_tps43/cartridge.toml), [trackball](../plugins/modules/trackball_34/cartridge.toml).

## Writing it to the chip

Put the cartridge into its half, and the USB cable into the same half. A cartridge is made for one half and doesn't fit the other, so each half can do this, also on a wireless keyboard.

```
python3 -m tuple_kb.cartridge write plugins/modules/knob_ec11/cartridge.toml
python3 -m tuple_kb.cartridge read
```

This needs Python 3.11 on macOS or Linux and nothing else; on Windows only `encode` works. On Linux your user has to be in the group that may use serial ports, `dialout` on Ubuntu and Debian. It finds the half's serial port, says which half it is, writes, reads everything back, and waits until the half says that it runs with the new description. If both halves of a wireless keyboard are on USB, add `--half lhs` or `--half rhs`. If it is interrupted, the chip's checksum is wrong and the cartridge stays off until it is written again.

`read` also says when something is wrong: no chip answers, it was never written or only in part, it needs a newer firmware, or the sensor on the cartridge doesn't answer.

`encode` writes the bytes to a file instead, for another programmer.

A mistake in the file is named with its place before anything is written, such as `knobs[0]: MOSI is already used by keys.columns`.

## The fields

`name` is needed, 1 to 32 bytes. Everything else can be left out.

| field | what it says |
|---|---|
| `button` | `true` for a push button from COL1 to ROW4, which takes none of the lines below |
| `lights` | how many LEDs there are. The firmware only stores the number so far |
| `[keys]` | a [matrix](port.md#keys-on-a-module): its `columns` are lines, its `rows` some of ROW0 to ROW4. A diode for each key, from the column to the row |
| `[[knobs]]` | up to three. `lines` are A and B, `pulses` and `detents` are per turn, from the encoder's data sheet. `pull-ups = true` if its board has its own, of 100 kΩ: then the controller's stay off, which saves a battery about 0.4 mA |
| `[[axes]]` | a stick or a wheel that gives a voltage between 0 and 3.3 V. `line` is GPIO1 or GPIO2, `moves` is `x`, `y`, `scroll-x` or `scroll-y`, `speed` is in percent, `reversed` turns it round. Where it stands when it is plugged in is its middle |
| `[sensor]` | one [pointing sensor](#sensors) |
| `[pointer]` | what the pointer does besides moving. `scroll-layers`: moving scrolls while one of them is on. `scroll-step`: counts for one step of scrolling, below 0 to scroll the other way round. `typing-ms`: how long after a key it is left alone, movement, taps and all, for one that a typing hand can brush |
| `[layers.…]` | what the [keys and knobs do](#layers) |

**Lines** are GPIO1, GPIO2, SCLK, MOSI, MISO and CS. Each is used once. SDA and SCL always belong to the memory chip and to I2C sensors.

## Layers

The first three layers of every keyboard are `base`, `fn` and `system`, and a description can say something for each. The keys come row by row, then the `button`, then for every knob what it does turned left and turned right.

- The names are those of the [keymap](../tuple_kb/build/firmware/keycodes.py), and a modifier can go before a key: `LCtrl+C`.
- `@fn` holds a layer, `___` does what the layer below does, `xxx` does nothing. `Mouse1` to `Mouse3` are the mouse buttons.
- Keys that only one of the two firmwares has, such as those for RGB and Bluetooth, can't be on a cartridge.

These are defaults. The keyboard's own keymap has a place for every key and knob of a cartridge in each half, and what is put there [wins](firmware.md#cartridges).

In a cartridge for the rhs the board sits turned by half a turn. The firmware turns the keys and the pointer back, so the first key is always the upper left one, as you see it, and a description needn't say which half it is for.

## Sensors

| `kind` | what | lines |
|---|---|---|
| `pmw3610` | PixArt's PMW3610, for a trackball. `cpi`: 200 to 3200 in steps of 200 | SCLK, MOSI and MISO for its one data line, CS, GPIO1 "moved", GPIO2 reset |
| `iqs5xx` | Azoteq's IQS5xx trackpads, such as the TPS43. `taps = false`: a tap doesn't click. `holds = true`: a finger that rests for a moment holds the button, to drag | SDA, SCL, GPIO1 "ready", GPIO2 reset |
| `registers` | any I2C sensor that is read from fixed registers | SDA, SCL |

All of them take `turn`, 0, 90, 180 or 270 degrees clockwise as the sensor is mounted, and `speed` in percent.

`registers` needs to know how the sensor is read. This one counts movements in two registers:

```toml
name = "Some sensor"

[sensor]
kind = "registers"
address = 0x63
start = [[0x10, 0x01], 20, [0x11, 0x07]]    # writes: a register and its bytes. A number alone is a wait in ms
read = 0x20                                 # the first register to read
count = 2                                   # how many bytes
x = 0                                       # where X and Y are in them
y = 1
```

It can also have `register-bytes` and `value-bytes` (1 or 2), `big-endian`, `unsigned`, `leans` for a stick that says how far it leans (the most it says), and `after`, which is written after every look. It is looked at every 8 ms. A sensor that needs more than that, such as one that has to be answered or loaded with a program, needs code in [`core/`](../tuple_kb/build/firmware/cartridge/core).

## Limits

- 6 × 5 keys and the push button; three knobs; two axes; one sensor.
- 1024 bytes. The largest matrix with all three layers takes less than half of that.
- A cartridge can have both a sensor and axes, such as a trackpad on I2C and a wheel. Both then move the pointer.
- What the lines can take is on the [port's page](port.md#the-rules).

## The bytes

The header is 8 bytes: `TC`, the format (1), a spare byte, the length of everything, and a CRC-16/CCITT-FALSE of everything but itself. Then come records of a tag, a length and the data. A firmware skips a tag that it doesn't know, so a later format can add some. All numbers have their lower byte first.

| tag | | data |
|---|---|---|
| 1 | name | UTF-8 |
| 2 | keys | how many columns, the columns' lines, the rows |
| 3 | push button | none |
| 4 | knob | two lines, changes of the contacts per detent, whether it has its own pull-ups |
| 5 | axis | line, what it moves, reversed, speed (2 bytes) |
| 6 | sensor | kind, quarter turns, speed (2), cpi (2), `taps` (1) and `holds` (2) as bits |
| 7 | registers | how to read it |
| 8 | pointer | step (2), layers as bits, `typing-ms` (2) |
| 9 | lights | how many |
| 10 | layer | its number, then 3 bytes for each key, button and turn: kind and value (2) |

Lines are numbered from 0 in the order above. [`binary.py`](../tuple_kb/core/cartridge/binary.py) writes the bytes and [`description.c`](../tuple_kb/build/firmware/cartridge/core/description.c) reads them.

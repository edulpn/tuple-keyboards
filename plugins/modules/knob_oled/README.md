# Rotary knob with a small screen (EC11, 0.91 inch OLED)

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › Rotary knob with a small screen (EC11, 0.91 inch OLED)

The [knob](../knob_ec11/README.md) and a 128 × 32 screen in one [bay](../../../docs/modules.md#bays).

![Tuple58 with the knob and the screen on the left half and a trackball on the right one](images/case.png)

| from above | from below |
|---|---|
| ![the board from above](images/above.png) | ![the board from below](images/below.png) |

- **For the left half.** There the screen is in front of the knob. On the right half a module goes in turned by half a turn: the picture is turned back, but the knob stands between you and the screen.
- **The knob** works as on [its own module](../knob_ec11/README.md): the same encoder, push button, resistors and keymap. It is printed too: `…-knob-oled-knob`.
- **Its [parts](../../../keyboards/tuple58/parts.md#knob-oled)** and its lid are listed and printed like those of the other modules.

## What the screen shows

| | wired | wireless |
|---|---|---|
| on the half that talks to the computer | the layer, and whether caps lock is on | ZMK's standard screen: the layer, USB or Bluetooth, the battery |
| on the other half | the same | its own battery, and whether it is connected |

- **Wireless, a [pointing module](../../../docs/pointing.md) decides which half that is:** the one that has it. With the trackball on the right, the screen on the left shows the battery and the connection only.
- **On a battery it costs a lot.** These screens draw about 10 to 25 mA while they are lit, more than the rest of the half together. ZMK turns it off after 30 seconds without a key.
- **Wired,** it goes off after a minute.

## The screen

Any 0.91 inch SSD1306 board with four holes at one end, up to 39 × 13 mm. **Measure it before you print the lid:** they are sold from 36 to 41 mm long. The one in the parts list is 38 × 12 mm, by its [data sheet](https://www.lcsc.com/product-detail/C5248081.html). **Sellers have the holes in different orders,** the supply and ground too, so join them by name and not by place.

1. Solder everything underneath, then the encoder from above. Cut its pins short and tape them over: the flat cable lies right under them.
2. Solder four thin insulated wires, 30 mm long, to the pads `GND`, `VCC`, `SCL` and `SDA`, and to the holes of the same names on the screen's board. Read the names on the screen itself. Cut these wires short under our board too.
3. Stick foam tape on our board behind the pads, as thick as it takes to press the screen up into its pocket in the lid: there are 4.3 mm from our board to the lid, so 4.3 mm less the screen's thickness and a little more. With most screens that is one or two layers of the 1 mm tape.
4. Plug it in and try it before you close the lid.
5. Put four M2 inserts into the posts under the lid. Lay the screen into the pocket, its holes at the end where the window is further from the pocket's edge (8 mm, and 4 mm at the other end), the board over it, and put in the four M2 × 5 screws.

**Not tried yet:** which way up the picture is, and where the glass sits on the board you buy. If it is upside down, swap the two rotations in [`screen.c`](../../../tuple_kb/build/firmware/screen.c) (wired) or `segment-remap` and `com-invdir` in the half's `.overlay` (wireless).

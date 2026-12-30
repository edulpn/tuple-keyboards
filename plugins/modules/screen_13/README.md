# Screen (1.3 inch OLED)

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › Screen (1.3 inch OLED)

A 128 × 64 screen that fills the [bay](../../../docs/modules.md#bays), for a half that needs nothing else there.

![Tuple58 with the touchscreen module on the left half and this screen on the right one](../own_controller/images/case.png)

It shows the same as the [small one beside the knob](../knob_oled/README.md#what-the-screen-shows), larger: the keyboard's name, the layer that is on, and whether caps lock is. It goes off after a minute without a key, on a wireless half after half a minute. Lit, it draws up to 40 mA by our estimate, which on a battery is a lot.

## The screen

**Measure it before you print the lid.** The common 1.3 inch boards with four pins, `GND`, `VCC`, `SCL` and `SDA`, look alike, but makers don't agree on their size. The lid has room for **35.6 × 33.7 mm, 2.9 mm thick with the glass**. Larger ones, such as Waveshare's (40.5 × 37.5 mm), don't fit.

- **Take one without its pins soldered in.** They would stand in the way of the board behind it.
- **The chip on it may be an SH1106 or an SSD1306.** The firmware sees which one it is.
- **Its address has to be 0x3C.** That is printed as `0x78` on many boards, and is how they come.

## The board behind it

| from above | from below |
|---|---|
| ![the board from above](images/above.png) | ![the board from below](images/below.png) |

A small adapter from the cable to six holes with names, the same one that a [module with its own controller](../own_controller/README.md) has. It also has the pull-ups for I2C and the resistor that tells the half [to ask what this is](../../../docs/modules.md#how-a-half-knows-its-module). The screen needs four of the holes; `INT` and `RAW` stay empty.

## Putting it together

**The steps say where things go on the left half.** A module goes into the right half turned by half a turn, so there left is right and the back is the front.

1. Solder everything underneath: the cable connector, the three resistors and the capacitor. [Measure](../../../docs/building.md#9-modules) between the connector's pins.
2. Solder four thin insulated wires, 30 mm long, to `GND`, `3V3`, `SCL` and `SDA`. `3V3` goes to the screen's `VCC`, the others to the holes of the same names. **Read the names on the screen itself,** as sellers have the four in different orders. Cut the wires short on both sides.
3. Plug it in and try it.
4. Stick the screen into its pocket under the lid with two strips of thin double-sided tape on the dark border of the glass, above and below the window. The four holes go towards the back on the left half, and **towards the front on the right one**. **The lid's window is a little off the pocket's middle,** as the picture is on most of these boards.
5. Stick the adapter behind it with 1.5 mm foam tape, the connector facing down. **Its six holes go on the same side as the screen's four.** From front to back the connector is in the middle of the lid. Sideways it is off the middle by 8.7 mm, to the right on the left half and to the left on the right one, so that the adapter's long edge ends 2 mm before the bay's. The cable is made for that place.

**Not tried yet:** which way up the picture is, and whether the window sits right over it on the screen you buy. If it is upside down, see [the small one's page](../knob_oled/README.md#the-screen).

# Power and link

[Home](../README.md) › Docs › [Platform design](design.md) › Power and link

Where 5 V comes from, how the two halves talk, and what the battery has to do.

## 5 V

The controller's RAW pin is USB 5 V on an RP2040 board and [the battery on a nice!nano](https://nicekeyboards.com/docs/nice-nano/pinout-schematic). One [solder jumper](half-board.md#solder-jumpers) joins it to the board's 5 V line, which feeds the link jack and the LEDs. The [module port](port.md) has RAW itself, so a module gets 5 V on a wired build and the battery on a wireless one.

The jumper is open as delivered and closed on wired builds only. Left open on a wireless board, it keeps the battery away from the LEDs and the jack, and two batteries can't be joined through the link cable even if someone fits the jack.

## Link between the halves

- **Wireless:** Bluetooth, through [ZMK](https://zmk.dev/docs/features/split-keyboards). No cable, and the jack is not fitted.
- **Wired:** a USB-C jack on each half and any USB-C cable with data lines between them, carrying 5 V, ground and a serial link in each direction at 115,200 baud, with [QMK's split support](https://docs.qmk.fm/features/split_keyboard). It isn't USB; only the plugs and the cable are.
- **Only one half goes on USB.** With both plugged in, the cable joins two USB supplies, and the stronger one can push more than 1 A into the other computer's port. The fuses don't stop that; only a controller with [a diode before RAW](controllers.md) does. For the same reason, **never plug a charger or a computer into the link jack** while the keyboard is on USB.

### Why USB-C

- **It can be plugged in while powered.** Each contact of the plug slides along its own partner only, and the [USB-C specification](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf) (table 3-5) has ground and 5 V touch before the data lines. The rest takes a few small parts: a 680 Ω resistor and a 560 pF capacitor at each link pin, and a 0.75 A resettable fuse in the 5 V line. A diode at each data contact leads static to ground, which a cable brings along when it is plugged in. The capacitors are there for the rush of current into an empty half, which shifts the cable's ground by volts for a few microseconds. In the [circuit simulation](checks.md#circuit-simulation), whichever end goes in last, every pin of a running RP2040 stays at worst 0.21 V below its limit, 0.5 V above the chip's own supply ([datasheet](https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf), 5.5.3).
- **The half that is just starting is protected by the resistors.** Its 3.3 V can take most of a millisecond to come up, because some regulators give only [50 mA into an empty line](https://www.diodes.com/assets/Datasheets/AP2112.pdf), and the data contacts may touch before that. The other half's data line is then above the chip's own supply, which the datasheet doesn't allow for. The resistors keep whatever flows into such a pin to 2.7 mA at worst, less than the 4 mA a pin gives in ordinary use.
- **One set of holes fits both halves.** The through-hole jack ([GCT USB4085](https://gct.co/connector/usb4085)) has a mirror image of itself in its 16 holes. Turning the board over also swaps its two data contacts, so an ordinary cable joins one half's TX to the other's RX, and the firmware has nothing to swap.
- **It drops less voltage** than a thin audio cable, which the [LEDs](half-board.md#rgb) on the far half need.
- **The wrong port shouldn't do harm.** With nothing else plugged in, a computer's USB-A port at the link jack only powers the keyboard; a USB-C port doesn't even switch its 5 V on, because the jack has none of the resistors it looks for. A computer's data lines [stand being driven](https://ryanis.cool/cosmos/blog/dual-usb-c-on-split-keyboards-is-hard/). They give 3.6 V at most, and when they pull the other way the resistors keep the current out of the RP2040 to 5 mA, of the 50 mA all its pins together can give. A USB-A charger only joins the two data lines, or holds them at a few volts.

**TRRS**, the usual audio jack, was the first choice and didn't pass. On its way in, the plug joins neighbouring contacts, up to all four at once, which puts 5 V on data lines and shorts it to ground. In a study that isn't part of this repo, series resistors with Zener and Schottky diodes were simulated at each of 155 ways the contacts can touch. Values that kept the pins below 3.7 V left the data at 0.3 V, where the other half needs 2.0 V to read a one; values that got the data to 1.2 V let the pins rise to 4.7 V.

## Battery

For wireless builds only.

- **One single-cell lithium battery per half, 500 mAh**, with its own protection circuit. The nice!nano v2 charges at 100 mA as delivered; its faster setting is only for cells [above 500 mAh](https://nicekeyboards.com/docs/nice-nano/pinout-schematic).
- A through-hole JST PH socket and a slide switch. The socket is on the underside of the board, beside the battery: with its plug in it is [8 mm tall](https://www.jst-mfg.com/product/pdf/eng/ePH.pdf), more than there is room for above the board. The socket's [three holes](half-board.md#both-ways-up) keep the polarity right on both halves. Both faces mark it, because it is not standard between battery sellers.
- The switch disconnects the battery from the controller, charger included: the battery charges only with the switch on.
- **Expected runtime**, from [ZMK's published power figures](https://zmk.dev/power-profiler), never asleep, 2 % of the time typing:

| battery | main half, no pointer | main half with a trackpad, used 2 h a day | other half |
|---|---|---|---|
| 110 mAh | 7 days | 5 days | 6 weeks |
| 500 mAh | 31 days | 24 days | 5 months |
| 1000 mAh | 58 days | 45 days | 8 months |

The half with the pointer [is the main one](pointing.md#which-half-talks-to-the-computer).

The trackpad column takes 2.23 mA while tracking and 23 µA in low power, from [Azoteq's datasheet](https://www.azoteq.com/images/stories/pdf/proxsense_i2c_trackpad_datasheet.pdf), which measured them on the larger TPS65. If the trackpad never entered low power, 500 mAh would last about 8 days, so that is measured on a real one ([risk 3](roadmap.md#risks-to-settle-first)). A knob that rests with both contacts closed takes 30 µA: the other half then lasts 4 months. The [trackball's](../plugins/modules/trackball_34/README.md) sensor draws 0.6 mA while the ball moves, about a quarter as much. A [screen](../plugins/modules/knob_oled/README.md) draws far more than either: at 10 mA for four hours a day, 500 mAh last about 9 days.

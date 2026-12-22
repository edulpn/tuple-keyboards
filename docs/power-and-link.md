# Power and link

[Home](../README.md) › Docs › [Platform design](design.md) › Power and link

Where 5 V comes from, how the two halves talk, and what the battery has to do.

## 5 V

The controller's RAW pin is USB 5 V on an RP2040 board and [the battery on a nice!nano](https://nicekeyboards.com/docs/nice-nano/pinout-schematic). One [solder jumper](half-board.md#solder-jumpers) joins it to the board's 5 V line, which feeds the link jack, the LEDs and the [module connector's](modules.md#connector) 5 V pin.

The jumper is open as delivered and closed on wired builds only. Left open on a wireless board, it keeps the battery away from all three, and two batteries can't be joined through the link cable even if someone fits the jack.

## Link between the halves

- **Wireless:** Bluetooth, through [ZMK](https://zmk.dev/docs/features/split-keyboards). No cable, and the jack is not fitted.
- **Wired:** a through-hole TRRS jack and cable carrying 5 V, ground, TX and RX, with [QMK's split support](https://docs.qmk.fm/features/split_keyboard). Both halves are the same board, so a straight cable joins TX to TX, and the firmware swaps the pins on the half that is on USB. On the RP2040 QMK does that with its [PIO serial driver](https://docs.qmk.fm/platformdev_rp2040), at full duplex; the chip's own UART can't swap these two pins.
- **Only one half goes on USB.** With both plugged in, the cable joins two USB supplies.

### Plugging in while powered

A TRRS plug joins neighbouring contacts for a moment as it goes in, which can put 5 V on a data line and destroy a controller.

- **The limits**, from the [RP2040's datasheet](https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf): a pin may be at most 0.5 V above the chip's supply, and 3.63 V while the chip is unpowered. The 3.3 V supply itself may not go above 3.63 V either.
- **The protection:** a series resistor and a clamp on each data line, and a fuse in the 5 V line. A resistor alone limits the current but not the voltage. The clamp is a part on the board: the datasheet promises none inside the chip, so the simulation may not assume one. A clamp to 3.3 V pushes current into that supply, so the simulation watches the supply too.
- The circuit simulation covers every plug position, with each half powered and unpowered ([risk 1](roadmap.md#risks-to-settle-first)). If no values are safe in all of them, the connector changes.
- The docs still tell people to unplug USB first.

## Battery

For wireless builds only.

- **One single-cell lithium battery per half, 500 mAh**, with its own protection circuit. The nice!nano v2 charges at 100 mA as delivered; its faster setting is only for cells [above 500 mAh](https://nicekeyboards.com/docs/nice-nano/pinout-schematic).
- A through-hole JST PH socket and a slide switch. The socket's [three holes](half-board.md#both-ways-up) keep the polarity right on both halves. Both faces mark it, because it is not standard between battery sellers.
- The switch disconnects the battery from the controller, charger included: the battery charges only with the switch on.
- **Expected runtime**, from [ZMK's published power figures](https://zmk.dev/power-profiler), never asleep, 2 % of the time typing:

| battery | main half | half with a trackpad, used 2 h a day |
|---|---|---|
| 110 mAh | 7 days | 15 days |
| 500 mAh | 31 days | 62 days |
| 1000 mAh | 58 days | 110 days |

The trackpad column takes 2.23 mA while tracking and 23 µA in low power, from [Azoteq's datasheet](https://www.azoteq.com/images/stories/pdf/proxsense_i2c_trackpad_datasheet.pdf), which measured them on the larger TPS65. If the trackpad never entered low power, 500 mAh would last about 8 days, so that is measured on a real one ([risk 3](roadmap.md#risks-to-settle-first)).

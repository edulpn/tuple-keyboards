# Azoteq TPS43 trackpad

[Home](../../../README.md) › Docs › [Plugins](../../../docs/plugins.md) › Azoteq TPS43 trackpad

A 43.3 × 40.3 mm trackpad for two fingers, on I2C at address 0x74, with an adapter board of ours underneath.

| from above | from below |
|---|---|
| ![the adapter from above](images/above.png) | ![the adapter from below](images/below.png) |

- **The trackpad** is stuck into a pocket in the [lid](../../../docs/case.md) from below, with its own adhesive. Its notch goes to the back of the keyboard on the lhs and **to the front on the rhs**, as the module is [turned](../../../docs/modules.md#connector) there. The pocket takes it either way round. The lid is 1 mm thick there, and a fine groove on top shows where the trackpad is. It senses through up to 3 mm of plastic, and best through 1 mm.
- **Six bent wires** join its labelled pads to the adapter's holes, [by name](#the-wires). Its small cable connector stays unused: there is no cable to choose or to put in the wrong way round.
- **The adapter** has the pull-ups for I2C (4.7 kΩ), a 100 nF capacitor and the cable connector, all underneath. GPIO 1 is the trackpad's "data ready" output and GPIO 2 its reset.
- **On the rhs** it is [turned by half a turn](../../../docs/modules.md#connector), which the firmware has to undo.

## The wires

Each wire joins two pads of the same name. **Read the names on your trackpad first,** as their order has changed over the years:

| | |
|---|---|
| newer ones, and the adapter | `RDY` `RST` `GND` `3V3` `SCL` `SDA` |
| older ones (AZC279A01 or B01 printed on the board) | `RDY` `SDA` `GND` `3V3` `SCL` `RST` |

On an older one the wires for `RST` and `SDA` cross each other: use thin insulated wire for those two. With all six straight across it doesn't answer, but nothing breaks, as ground and 3.3 V are in the same place.

## Sources

The figures and the order of the pads are from Azoteq's [datasheet](https://www.azoteq.com/images/stories/pdf/proxsense_i2c_trackpad_datasheet.pdf), v1.06 (tables 1.1 and 2.1, figure 2.1, section 1.8). The older order is in its v1.02, which some shops still show. Where the pads are on the trackpad is measured from its figure, which gives no dimensions, so check the adapter against a real one before soldering. An [open adapter](https://github.com/sadekbaroudi/vik/tree/master/pcb/azoteq-tps) for it uses the same order and pull-ups.

Azoteq has discontinued it; what is left is reseller stock.

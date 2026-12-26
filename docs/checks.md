# Checks

[Home](../README.md) › Docs › [Platform design](design.md) › Checks

What has to pass before anything is released. Each check reads the same [design and parts](code.md#the-design-model) as the generators, and is itself shown to catch a fault.

| check | what it proves |
|---|---|
| resolver tests | each of the [resolver's rules](code.md#the-resolver) accepts a good design and refuses a broken one |
| layer test | the [import rules](code.md#layers) hold |
| board | DRC clean, nothing unconnected, both ways up, the [antenna's keep-out](controllers.md#how-it-sits-on-the-board) free of copper |
| copper simulation | from the copper alone, for both halves: every key at its position, no ghosting, every module and link signal at the right pin, with each build's parts fitted or left off, the battery the right way round on both halves, and reaching nothing but the controller on a wireless build |
| [circuit simulation](#circuit-simulation) | the link's pins while it is plugged in and pulled out, its data, the LEDs' supply and data |
| power budget | USB current with RGB at its cap; battery runtime per half |
| case | no overlaps, clearances, assembly paths, printing without supports, every module in its bay |
| firmware | QMK and ZMK compile for every build; pins and key positions match the copper; each half knows its side; the nRF52840's NFC pins are freed, and its matrix can wake it from deep sleep |
| same board | every build of a keyboard uses the same Gerbers |
| documentation | the figures quoted on a page match what the checks returned |

## Circuit simulation

`python3 -m tuple_kb check` runs it in [ngspice](https://ngspice.sourceforge.io) and prints every figure with its limit. Each value is at its worst for the check at hand: USB at its highest and its lowest, a controller with and without a diode and a fuse before RAW, fuses that have tripped before, the longest cable. The values and where they come from are in [`tuple_kb/core/values.py`](../tuple_kb/core/values.py).

- **[Link](power-and-link.md#link-between-the-halves), while plugging in and pulling out:** one half is on USB, the other has no power or was unplugged a moment ago. The cable is already in either one. Ground and 5 V touch together or one before the other, then the data lines. No pin of a running RP2040 may leave the range its datasheet gives, the running half may not restart, and hardly any current may flow into a pin of the half whose own supply is still rising, with a fast 3.3 V regulator and a slow one.
- **Link wiring:** once joined, each half's RX follows the other one's TX. That turning the board over swaps the two at the jack is taken as given here.
- **Link data:** a one and a zero at the receiving pin, through a 2 m cable, at the link's speed.
- **LED supply:** the voltage at the far half's last LED, with every LED at the [brightness cap](half-board.md#rgb).
- **LED data:** how long a one and a zero last at the first LED, at both ends of the supply, against what the LED accepts.

What it doesn't cover: static discharge, interference, contacts that bounce, and a damaged plug or cable. The [USB-C specification](power-and-link.md#why-usb-c) has 5 V touch 0.20 ± 0.10 mm before the data (figure 3-1). The simulation assumes 0.1 ms between them, the shortest of those at 1 m/s.

## Rules for every check

- **Negative controls:** every check is also run on an input broken on purpose, and has to fail. One can't: a half whose capacitors are still full has no way to pull the other one's 3.3 V down.
- **CI** runs all of it on pull requests, skips what a change can't reach, and compares the outputs with the base. A change that is not a design change must leave them identical.
- Simulation does not prove a part works in the hand. Pages say plainly what has been built and what has only been checked.

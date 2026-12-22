# Checks

[Home](../README.md) › Docs › [Platform design](design.md) › Checks

What has to pass before anything is released. Each check reads the same [design and parts](code.md#the-design-model) as the generators, and is itself shown to catch a fault.

| check | what it proves |
|---|---|
| resolver tests | each of the [resolver's rules](code.md#the-resolver) accepts a good design and refuses a broken one |
| layer test | the [import rules](code.md#layers) hold |
| board | DRC clean, nothing unconnected, both ways up, the [antenna's keep-out](controllers.md#how-it-sits-on-the-board) free of copper |
| copper simulation | from the copper alone, for both halves: every key at its position, no ghosting, every module and link signal at the right pin, with each build's parts fitted or left off, the battery the right way round on both halves, and reaching nothing but the controller on a wireless build |
| circuit simulation | LED data margin and supply, link signals and hot plugging, supply drops |
| power budget | USB current with RGB at its cap; battery runtime per half |
| case | no overlaps, clearances, assembly paths, printing without supports, every module in its bay |
| firmware | QMK and ZMK compile for every build; pins and key positions match the copper; each half knows its side; the nRF52840's NFC pins are freed, and its matrix can wake it from deep sleep |
| same board | every build of a keyboard uses the same Gerbers |
| documentation | the figures quoted on a page match what the checks returned |

- **Negative controls:** every check is also run on an input broken on purpose, and has to fail.
- **CI** runs all of it on pull requests, skips what a change can't reach, and compares the outputs with the base. A change that is not a design change must leave them identical.
- Simulation does not prove a part works in the hand. Pages say plainly what has been built and what has only been checked.

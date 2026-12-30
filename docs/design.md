# Platform design

[Home](../README.md) › Docs › Platform design

What Tuple has to do, and where each part of the design is described. **Status: approved, 2026-12-22.** Nothing here has been built yet; the pages say what still has to be proven, and the [roadmap](roadmap.md) says when.

| page | what it covers |
|---|---|
| [Controllers](controllers.md) | which boards fit, and what every pin does |
| [Half board](half-board.md) | one reversible board, the key matrix, RGB, the solder jumpers |
| [Power and link](power-and-link.md) | 5 V, the cable or Bluetooth between the halves, the battery |
| [Modules](modules.md) | the bays, a module's own board, and all the modules there are |
| [A module with its own controller](own-controller.md) | how to make one that needs no new firmware |
| [Module port](port.md) | the 22 contacts between a half and its module, and what they are good for |
| [Case](case.md) | the four printed parts, the tent, the openings, printing, screws |
| [Firmware](firmware.md) | QMK and ZMK, the keymap, putting it on |
| [Ordering](ordering.md) | boards, parts, prints and hardware |
| [Build guide](building.md) | from loose parts to a keyboard |
| [Daily use](daily-use.md) | pointers, Bluetooth, the battery, changing a module |
| [Code](code.md) | layers, the design model, plugins, the resolver |
| [Checks](checks.md) | what has to pass, and how each check is itself checked |
| [Roadmap](roadmap.md) | the risks to settle first, and the phases |
| [Tuple58](../keyboards/tuple58/README.md) | the first keyboard: keys, bay, sizes |

## Requirements

1. **True split.** Two separate halves, `lhs` and `rhs`.
2. **One reversible board.** The same half board serves both halves of a keyboard: the right half is the left one flipped over.
3. **One board for every electronic build.** Wired or wireless, with or without RGB: the same Gerbers. What changes is which parts are fitted and which solder jumpers are closed. Leaving the RGB parts off gives a working keyboard without RGB.
4. **Wired or wireless is chosen when building.** A wireless keyboard has no cable between its halves, and its main half also works over USB.
5. **Modules are plugins.** Trackpads, knobs, pointing sticks and screens are added without editing the core.
6. **Easy to build by hand.** Every part can be soldered with an iron and flux. The small surface-mount ones all go on the underside, so a board assembler can fit them instead; nothing depends on that. The two halves' undersides are opposite faces of the same board, so that is two assembly jobs, one per half.
7. **Everything from code.** Boards, case, firmware definitions, parts lists and pictures are generated.
8. **Checked, not eyeballed.** Every output passes simulations and fit checks, and every check is shown to fail on a deliberately broken input.

### Not in the first version

- RGB on wireless builds ([why](half-board.md#rgb)).
- Switching one keyboard between a cable and Bluetooth for the link between its halves.
- A wireless dongle.
- Plugins as separately installed packages. They are folders in this repository; the interface allows moving them out later.

## Case

Each half has a tub, a plate floating on foam pads, a frame and a lid over the bay. M3 screws and heat-set inserts, M2 for the board and the lid. Every part prints without supports. The inner side is raised, and the battery lies in the space under it. It is described on [its own page](case.md).

## What Compose taught

Tuple follows [Compose](https://github.com/edulpn/compose-keyboards), a platform for one-piece split keyboards.

| on Compose | on Tuple |
|---|---|
| the layout and the geometry are worked out when a module is imported, so a process builds one keyboard | nothing happens at import; a `Design` value is passed to whatever needs it |
| the case and the half board import each other | layers with one direction, checked in CI from the first commit |
| RGB and switch type are flags in the board code | they are plugins |
| part sizes are typed again in the checks | a part is defined once, and everything reads that definition |
| each layout's boards needed hand-laid copper, found late | hand-laid copper is a normal, checked input of a keyboard |
| boards could not be compared byte for byte | item ids are derived from content, so the same input gives the same file |

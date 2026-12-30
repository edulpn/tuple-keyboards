# Checks

[Home](../README.md) › Docs › [Platform design](design.md) › Checks

What has to pass before anything is released. Each check reads the same [design and parts](code.md#the-design-model) as the generators, and is itself shown to catch a fault.

| check | what it proves |
|---|---|
| resolver tests | each of the [resolver's rules](code.md#the-resolver) accepts a good design and refuses a broken one |
| layer test | the [import rules](code.md#layers) hold |
| [board](#the-board) | KiCad's design rules, both halves as built, and the copper's resistance |
| [modules' boards](#the-modules-boards) | the same rules, and a cable that reaches |
| [circuit simulation](#circuit-simulation) | the link's pins while it is plugged in and pulled out, its data, the LEDs' supply and data |
| power budget | USB current with RGB at its cap; battery runtime per half |
| [case](#the-case) | nothing overlaps, the plate moves freely, the parts go together and print without supports |
| [firmware](#the-firmware) | keys, knobs and signals are on the pins their copper leads to; each half knows its side; it compiles for every build |
| same board | every build of a keyboard uses the same Gerbers |
| documentation | the figures quoted on a page match what the checks returned |

## The board

Part of `python3 -m tuple_kb check`. The rhs is always the same board turned over.

- **Design rules:** KiCad finds no violation and nothing unconnected. So all copper of one net is joined, and no two nets touch.
- **Both halves as built:** every part of the build goes to its place, the right way up, and each of its contacts has to meet the net that the circuit needs: the controller's pins, every switch, diode and LED, the LED buffer, the module connector, the jack, the reset button, the battery socket and its switch. Where the contacts are is written down apart from our footprints, and a test compares most of them with KiCad's own library. A pin that goes through the board also needs a hole wide enough for it.
- **The battery** is the right way round on both halves when its socket goes where the prints say, and it reaches nothing but the controller and the [module port's](port.md) RAW.
- **The prints:** every label is beside its own part and clearly nearer to it than to any other, on both faces. So is the name at each of the controller's holes that the [build guide](building.md#6-measure-before-the-controller) measures. Each face says which half has its switches there, and that has to be true.
- **No print is cut:** every word and line, by its real strokes, is on the board, 0.15 mm from each pad, hole and edge, cutouts included, and 0.1 mm from each via. KiCad's rules let a print cross a via that the solder mask covers, where it would come out broken, or lie in a cutout.
- **The module port:** its 22 contacts are in [their order](port.md#the-contacts) as seen from each face, each is wired to its signal, and a cable [the wrong way round](port.md#if-the-cable-is-wrong) joins no supply to anything but itself.
- **What fits:** parts on one side stay apart and inside the edge, none covers another one's soldered pins, nothing is under a screw's head, the module connector is on the [bay's middle line](modules.md#connector), and there is no ground round the [antenna](controllers.md#how-it-sits-on-the-board).
- **The link crosses:** a straight cable joins one half's TX to the other one's RX.
- **Resistance:** from the copper's real shape, ground pour included, at 60 °C: from the controller to the link's jack and back, and from the jack to the worst LED and back. Those limits are the values that the [circuit simulation](#circuit-simulation) counts with. On a wireless half, from the battery to the controller and back, at most 0.1 Ω.
- **The right values:** the value coded in the maker's number of each resistor, capacitor and regulator is the one that the design wants, each regulator gives the voltage that its line is called by, and the pull-ups for I2C suit its speed.

What it doesn't cover: how well the solder holds, and whether a part is on the market in the shape its drawing gives.

## The modules' boards

Also part of `check`, for each module the keyboard uses:

- **Design rules** and whole prints, as for the half board, parts that stay apart and inside the edge, and nothing under a screw's head.
- **The connector** is on the middle line, with its mouth to the right, or to the left on a board that hangs in the half board's opening. It carries exactly the signals and supplies the module's plugin asks for, each on its own contact.
- **Contacts:** every contact of a module's encoder, sensor, switches, sliders or wires has to meet its net. Where they are is written down apart from the boards, in [`contacts.py`](../tuple_kb/verify/board/contacts.py); a new module adds its own.
- **The port's rules:** the contacts are in [its order](port.md#the-contacts) for a module, and I2C has its pull-ups.
- **It says what it is:** the resistors for that win against the strongest pull-up or pull-down a controller has, and nothing else on the board holds those two lines.
- **Room to solder:** the pins that are soldered by hand are at least 0.55 mm from the connector's contacts, so that solder doesn't join them.
- **Prints:** a pad's name is beside that pad, and each resistor's, capacitor's and regulator's value beside that part, and clearly nearer to it than to one with another value. Where two small parts stand so close that their pads look as if the parts lay the other way, a line runs between them.
- **The cable** is long enough to turn back after its stiff ends, with 1 mm to spare. The trackball's goes the other way round, and a [test](../tests/test_trackball.py) shows that it reaches and folds away in the room it has. For it, the dial and the toggle switches [another one](../tests/test_opening.py) lowers the lid with the cable plugged in, step by step. Another test follows all 22 lines from the half to the module, on both halves, and which way the cable's contacts face after its turns.

## The case

Also part of `check`. The CAD model of the [case](case.md) is compared with everything that goes in it: the half board with every part at its full height, the switches where they go through the plate, the module, every screw, the battery on its tape and a little swollen, the keycaps up and pressed, and what comes in from outside: the largest USB-C plugs in both ports, the lever of the battery's switch and a fingertip that slides it, and a paper clip at the reset button. Those are placed by the parts on the board, so an opening in the wrong place is in their way.

- **Nothing overlaps**, on either half.
- **The plate moves:** pushed up, down and to all four sides as far as it can go, with the board, the keycaps, the module's cable, both plugs, the switch's lever and the paper clip, it touches nothing.
- **The lid lies free in the frame,** with 0.15 mm to spare on every side.
- **What has to touch does:** the foam under and over the plate, under the board and on the lid's post is squeezed by 20 to 40 %, and a module's posts end at its board. The frame lies in the tub with 0.15 mm to spare.
- **The soft foam fits:** nothing else is in its place, not even a module's cable or the battery; there is floor under it; and it lies under at least 40 % of each key. Where there is most room it leaves little air, and at the low edge a socket squeezes it to no less than 30 % of its thickness.
- **It goes together:** the plate with the board on it can be lowered into the tub.
- **It prints:** every part is one whole piece, and lying as it is printed, no face leans out by more than 52° from upright. That is 45° and the tent. A flat step may reach 0.5 mm past the layer before it.
- **Nothing starts in the air:** every layer lies within 0.5 mm of the one below it. A tip that hangs down has sloping faces, so only this finds it.
- **It holds on to the printer's bed:** no piece of a part's first layer is smaller than 6 mm².
- **The wall round the keys** is at least 2.9 mm thick from the case's inside to its outline, also after that has been straightened. Only the groove for the frame's lip goes into it.
- **No wall is too thin:** each part is cut into its layers, and wherever plastic stands alone it is at least 0.8 mm wide, measured to within 0.1 mm. That is one number, `THINNEST` in [`solids.py`](../tuple_kb/core/solids.py). Only a sloping edge may be thinner, for less than 1 mm of height. The [tests](../tests/test_walls.py) show that it finds a wall that is too thin.
- **A module's own parts** have to print the same way. The [trackball's](../tests/test_trackball.py) are also tried against each other: the ball touches nothing but its bearings and comes out by hand, the carrying ring goes in at its notches, turns, and then holds the ball.
- **They fit:** what stays in a module, such as a dial, its axle and a bezel, is checked against the lid, the frame, the keycaps, the module's board and its screws, like everything else in the case.
- **The inserts hold:** every heat-set insert, also in a module's own parts, has at least 0.8 mm of plastic all round, over its whole length.

What it doesn't cover: how strong and stiff printed plastic really is, and a printer that is off by more than 0.1 mm.

## The firmware

Part of `check`: the [firmware's](firmware.md) source files are read back as text and compared with the half board's copper, found by where each switch is.

- **Keys:** every key of the layout is on the row and column that its switch and diode lead to, on both halves, and none is missing.
- **The keymap:** every key and knob does what the keyboard's `keymap.py` says, in every layer.
- **Every module, whichever the build has:** no two [say the same](modules.md#how-a-half-knows-its-module), and its resistors, its address, its knob's clicks, its sliders, its screen and each of its keys are in the firmware's list as they are on its board, and its lines are on the pins that the copper leads to. The files are the same whatever modules a build has.
- **Pointers,** the trackpad and the trackball: the clock is no faster than the [simulated](#circuit-simulation) data line can take, and what they report reaches the computer. Their settings are what the module's plugin says: how the sensor is turned, its speeds, and the layers in which it scrolls or slows down.
- **Settings:** what the parts need is switched on, such as the speed of I2C, against a [list](../tuple_kb/verify/firmware/settings.py) written apart from what writes the files.
- **Wired:** TX and RX are on the link's pins at the simulated speed, and the pin that tells the halves apart is the jumper's, with its pull-up on. The link is switched on, both ways at once.
- **LEDs:** in the order of the data line on the board, on its pin, and never brighter than the [supply](#circuit-simulation) is made for, with a screen in either half too.
- **Wireless:** the NFC pins are freed, an unused half goes to sleep and any key wakes it, and the rhs talks to the computer.

A [test](../tests/test_firmware.py) plants a fault of each kind, over 120 in all, and each has to be found. CI then compiles every build with QMK's and ZMK's own tools, and the [example for a module's own controller](own-controller.md#the-program) with the Pico SDK, all at fixed versions.

The [modules' code](code.md#the-modules-firmware) is also run: a [test](../tests/test_modules.py) compiles it for the computer and plugs in each module on each half, [simulated](../tests/modules/module.c) line by line. It has to know every one, start nothing with one it doesn't know, and count each click, key press and movement. The simulation stops when two parts drive one line against each other, or at anything a [real sensor](../tests/modules/ball.c) or [chip](../tests/modules/chips.c) wouldn't put up with. For a module with a [controller of its own](own-controller.md) both sides run: the half's code and the code that such a module gets. What joins the code to QMK and to ZMK is run too, against stand-ins for both.

What it doesn't cover: how it behaves on a real controller. The [firmware page](firmware.md#not-proven-yet) lists what to try first.

## Circuit simulation

`python3 -m tuple_kb check` runs it in [ngspice](https://ngspice.sourceforge.io) and prints every figure with its limit. Each value is at its worst for the check at hand: USB at its highest and its lowest, a controller with and without a diode and a fuse before RAW, fuses that have tripped before, the longest cable. The values and where they come from are in [`tuple_kb/core/values.py`](../tuple_kb/core/values.py).

- **[Link](power-and-link.md#link-between-the-halves), while plugging in and pulling out:** one half is on USB, the other has no power or was unplugged a moment ago. The cable is already in either one. Ground and 5 V touch together or one before the other, then the data lines. No pin of a running RP2040 may leave the range its datasheet gives, the running half may not restart, and hardly any current may flow into a pin of the half whose own supply is still rising, with a fast 3.3 V regulator and a slow one.
- **Link wiring:** once joined, each half's RX follows the other one's TX. That turning the board over swaps the two at the jack is what the [board check](#the-board) shows.
- **Link data:** a one and a zero at the receiving pin, through a 2 m cable, at the link's speed.
- **LED supply:** the voltage at the far half's last LED, with every LED at the [brightness cap](half-board.md#brightness). The [resolver](code.md#the-resolver) refuses modules that leave too little.
- **The trackball's data line:** a bit from the controller is there in time through its resistor, and the sensor's answer wins against a MOSI that is held the other way, without too much current through its pin. The supply for the sensor's pins stays within what it takes.
- **LED data:** how long a one and a zero last at the first LED, at both ends of the supply, against what the LED accepts.

What it doesn't cover: static discharge, interference, contacts that bounce, and a damaged plug or cable. The [USB-C specification](power-and-link.md#why-usb-c) has 5 V touch 0.20 ± 0.10 mm before the data (figure 3-1). The simulation assumes 0.1 ms between them, the shortest of those at 1 m/s.

## Rules for every check

- **Negative controls:** every check is also run on an input broken on purpose, and has to fail. One can't: a half whose capacitors are still full has no way to pull the other one's 3.3 V down.
- **CI** runs all of it on every pull request. A change that is not a design change must leave the outputs identical; for now that is looked at by hand.
- Simulation does not prove a part works in the hand. Pages say plainly what has been built and what has only been checked.

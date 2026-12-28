# Daily use

[Home](../README.md) › Docs › [Platform design](design.md) › Daily use

What to know once the keyboard is built. Which key does what is on the keyboard's own page, such as [Tuple58's](../keyboards/tuple58/README.md#the-keymap).

**Nobody has used one yet,** so this says what the design is made to do.

## Pointers

- **Speed, direction and scrolling** are set [with keys](pointing.md#making-it-yours), and the keyboard keeps them.
- **The trackball's ball** comes out by hand. Wipe it and its three bearings when it starts to stick. When the pointer jumps, clean the lens at the bottom of the cup with a dry cotton bud. Put the carrying ring on before you carry the half or turn it over.

## Your hands

The keys are 27 mm above the desk at the little finger and 35 mm at the index finger, and the ball's top is 54 mm up. **A palm rest helps,** about 20 mm high, and so does a chair that is a little higher than usual.

## Wired

- **One USB cable, in either half,** and the link cable between them. [Never USB in both](power-and-link.md#link-between-the-halves) while they are linked.

## Bluetooth

A wireless keyboard remembers five computers.

1. **Choose a place:** hold `system` and press `1` to `5`.
2. **Pair:** look for the keyboard in the computer's Bluetooth settings. A place that is still free is visible by itself.
3. **Change computers** with the same keys. They also leave USB, if it was typing there.
4. **To use a place for another computer,** choose it, hold `fn` and `system` and press the upper right corner key. Also delete the keyboard on the computer that it was paired with.

**USB or Bluetooth:** the keyboard remembers which of the two it prefers, and uses the other one only while that isn't there.

- **A new one prefers USB,** so it types there as soon as [the half that talks to the computer](pointing.md#which-half-talks-to-the-computer) is plugged into one, also when you only wanted to charge it.
- **Choosing a place, `1` to `5`, makes it prefer Bluetooth** from then on. Plugging it in then changes nothing, as long as that computer is near.
- **`system` and `W`** changes from one to the other. A charger never makes a difference.

## Battery

- **Charge each half by itself,** at its own USB port, [with its switch on](power-and-link.md#battery). From empty that takes five to six hours.
- **After 2 hours without a key, the knob or the pointer a half sleeps,** unless it is on USB. Press a key on each half to wake both; the trackpad and the ball don't wake it.

## Changing a module

1. **Power off:** USB out, and the battery's switch off.
2. Take the lid's five screws out, and the module's flat cable out of the half board.
3. Put the other module in with its own lid, and that build's [firmware](firmware.md#putting-it-on) on both halves.
4. **Wireless, if the pointing module moves to the other half:** put `settings_reset.uf2` on both halves before the firmware, and pair every computer again. [The half with the pointer](pointing.md#which-half-talks-to-the-computer) talks to the computer, and without this the halves wouldn't find each other in their new roles.
5. **Another pointing module on the same half** starts with the speed and the angle that you had set for the old one. `system` and `-` puts them [back](pointing.md#making-it-yours).

## If something is wrong

The build guide has [a table](building.md#if-something-doesnt-work). Its lines about modules, Bluetooth and the battery also help later on.

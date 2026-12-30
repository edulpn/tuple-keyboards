# Daily use

[Home](../README.md) › Docs › [Platform design](design.md) › Daily use

What to know once the keyboard is built. Which key does what is on the keyboard's own page, such as [Tuple58's](../keyboards/tuple58/README.md#the-keymap).

**Nobody has used one yet,** so this says what the design is made to do.

## Pointers

- **Speed, direction and scrolling** are set [with keys](pointing.md#making-it-yours), and the keyboard keeps them.
- **The trackball's ball** comes out by hand. Wipe it and its three bearings when it starts to stick. When the pointer jumps, clean the lens at the bottom of the cup with a dry cotton bud. **First take the USB cable out, and on a wireless half switch the battery off too:** under the lens is a laser whose light you can't see, and with the ball out it shines at whoever looks in. Put the carrying ring on before you carry the half or turn it over.

## Your hands

On 3 mm rubber feet the keys are 30 mm above the desk at the little finger and 38 mm at the index finger, and the ball's top is 57 mm up. **A palm rest helps,** 20 to 25 mm high, and so does a chair that is a little higher than usual.

## Ports and switch

The case has no writing on it, so this is worth remembering:

- **At the back: USB,** for the computer or a charger.
- **On the inner side: the link,** for the cable to the other half only. On a wireless keyboard that opening is empty.
- **The battery switch,** at the back of a wireless one, is on towards the keys.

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
- **After 2 hours without a key, the knob or the pointer a half sleeps,** unless it is on USB. Press a key on each half to wake both; the trackpad, the ball, the dial and the sliders don't wake it. Nor do they wake a sleeping computer, on any keyboard: press a key for that.
- **When it is empty,** any USB charger will do, also for the half that doesn't talk to the computer. Leave its switch on.
- **To replace one that is old or has swollen:** switch off, open the case and pull its plug out. Then take dental floss or a strong thread, lead it under the cell through the two gaps in the frame round it (towards the keys it comes up in the notch of the raised floor; tweezers help), and saw through the foam tape. **Never pry with metal or bend it:** a cell that is pierced burns. It goes to a battery collection point.

## Changing a module

1. **Power off:** USB out, and the battery's switch off.
2. **With a trackball, take the ball out first.** It falls out when the lid is tipped.
3. Take the lid's five screws out, lift the lid, and take the module's flat cable out of the half board. The trackball's and the dial's lids come out [the way it went in](../plugins/modules/trackball_34/README.md#into-the-case), a little sideways: straight up, the cable's end catches under the half board.
4. Put the other module in with its own lid, and the power back on. That is all: the half finds out by itself [what it has now](modules.md#how-a-half-knows-its-module), and the firmware stays as it is.

**Never with the power on.** The flat cable has the supply beside the signals, and a half only looks for its module when it starts.

Any module goes on either half, also two of a kind. Only the [touchscreen](../plugins/modules/own_controller/README.md) needs a wired keyboard, and one without RGB. With a screen in either half, the LEDs under all keys get [a little darker](half-board.md#brightness) by themselves. The ball and the pad each keep the speed and the angle that you [set for them](pointing.md#making-it-yours), on each half.

## If something is wrong

The build guide has [a table](building.md#if-something-doesnt-work). Its lines about modules, Bluetooth and the battery also help later on.

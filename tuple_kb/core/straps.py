"""How a module without a chip of its own says what it is: resistors on its board hold MISO low or high, CS low, or both, and the firmware
looks at them when the controller starts. A module with neither is one whose sensor can be asked, and may hold CS high itself.
One combination is shared by all that have a chip on I2C."""
from tuple_kb.core.plugin import Plugin
from tuple_kb.core.signals import Signal

LINES = (Signal.MISO, Signal.MODULE_CS)
OPEN, LOW, HIGH = "open", "low", "high"
ASKED = (HIGH, OPEN)                    # by its address on I2C: for as many modules as there are addresses
_ENDS = {"GND": LOW, "3V3": HIGH}


def of(module: Plugin) -> tuple[str, str]:
    """What MISO and CS are held at, by the resistors on its board that are called `strap-...`."""
    held = dict.fromkeys(LINES, OPEN)
    for ref, part in (module.carrier.parts if module.carrier else {}).items():
        if not ref.startswith("strap-"):
            continue
        nets = {str(net) for net in part.nets.values()}
        lines, ends = [line for line in LINES if line in nets], [end for end in _ENDS if end in nets]
        if len(nets) != 2 or len(lines) != 1 or len(ends) != 1 or not part.part.id.startswith("resistor-"):
            raise ValueError(f"{module.id}: {ref} isn't a resistor from MISO or CS to ground or 3V3")
        if held[lines[0]] != OPEN:
            raise ValueError(f"{module.id} has two resistors that hold {lines[0]}")
        held[lines[0]] = _ENDS[ends[0]]
    if held[Signal.MODULE_CS] == HIGH:
        raise ValueError(f"{module.id} holds CS high, which says nothing: a sensor may do that too")
    return held[LINES[0]], held[LINES[1]]

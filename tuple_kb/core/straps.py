"""How a module without a chip of its own says what it is: resistors on its board hold MISO low or high, CS low, or both, and the firmware
looks at them when the controller starts. A module with neither is one whose sensor can be asked, and may hold CS high itself."""
from tuple_kb.core.plugin import Plugin
from tuple_kb.core.signals import Signal

LINES = (Signal.MISO, Signal.MODULE_CS)
OPEN, LOW, HIGH = "open", "low", "high"
_ENDS = {"GND": LOW, "3V3": HIGH}


def of(module: Plugin) -> tuple[str, str]:
    """What MISO and CS are held at, by the resistors on its board that are called `strap-...`."""
    held = dict.fromkeys(LINES, OPEN)
    for ref, part in (module.carrier.parts if module.carrier else {}).items():
        if ref.startswith("strap-"):
            line, end = part.nets["1"], part.nets["2"]
            held[Signal(line)] = _ENDS[end]
    if held[Signal.MODULE_CS] == HIGH:
        raise ValueError(f"{module.id} holds CS high, which says nothing: a sensor may do that too")
    return held[LINES[0]], held[LINES[1]]

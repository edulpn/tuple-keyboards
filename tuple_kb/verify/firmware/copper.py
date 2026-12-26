"""What the half board's copper joins, as the firmware sees it."""
from collections.abc import Mapping
from dataclasses import dataclass

from tuple_kb.build.half_board import lay_out
from tuple_kb.core.resolver import Design
from tuple_kb.core.signals import Jumper, Signal


@dataclass(frozen=True)
class Copper:
    """What the half board joins to what, on one half of one build."""
    nets: Mapping[str, str]                     # controller pin: net
    keys: Mapping[tuple[float, float], tuple[str, str]]     # where a switch is, in key pitches: its column's and its row's net
    button: tuple[str, str] | None              # a module's push button
    leds: tuple[tuple[float, float], ...]       # the switches with an LED, along the data line


def copper(design: Design, side: str) -> Copper:
    board, half = lay_out(design), design.halves[side]
    parts = {part.ref: part for part in board.parts}
    holes = {hole: str(net) for hole, net in parts["controller"].nets.items()}
    if half.jumpers[Jumper.COL5]:               # it joins its two pads
        ends = {str(net) for net in parts["jumper-col5"].nets.values()}
        holes = {hole: str(Signal.COL5) if net in ends else net for hole, net in holes.items()}
    nets = {pin.name: holes[hole] for hole, pin in design.controller.provides.pins.items() if hole in holes}
    diodes = {str(part.nets["A"]): part for part in board.parts if part.ref.startswith("key-diodes-")}
    keys, at = {}, lambda part: (part.at[0] / design.pitch[0], -part.at[1] / design.pitch[1])
    for switch in (part for part in board.parts if part.ref.startswith("key-switches-")):
        (diode,) = (diodes[str(net)] for net in switch.nets.values() if str(net) in diodes)
        keys[at(switch)] = _ends(switch, diode)
    pressed = any(module.needs.button for module in half.modules.values())
    return Copper(nets, keys, _ends(parts["module-button"], parts["button-diode"]) if pressed else None,
                  tuple(map(at, _chain([part for part in board.parts if part.ref.startswith("key-leds-")]))))


def _ends(switch, diode) -> tuple[str, str]:
    """From the column through the switch to the diode's anode, and out of its cathode to the row."""
    (column,) = {str(net) for net in switch.nets.values()} - {str(diode.nets["A"])}
    return column, str(diode.nets["K"])


def _chain(leds: list) -> list:
    """In the order the data goes through them."""
    fed_by = {str(led.nets["DIN"]): led for led in leds}
    if not leds:
        return []
    (net,) = fed_by.keys() - {str(led.nets["DOUT"]) for led in leds}
    out = []
    while net in fed_by:
        out.append(fed_by[net])
        net = str(fed_by[net].nets["DOUT"])
    return out

"""What the half board's copper joins, as the firmware sees it."""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from tuple_kb.build import module_board
from tuple_kb.build.half_board import lay_out
from tuple_kb.core.resolver import Design
from tuple_kb.core.signals import Jumper, Signal


@dataclass(frozen=True)
class Copper:
    """What the half board joins to what, on one half of one build."""
    nets: Mapping[str, str]                     # controller pin: net
    keys: Mapping[tuple[float, float], tuple[str, str]]     # where a switch is, in key pitches: its column's and row's nets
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
    keys |= _on_modules(design, side, parts["module-connector"])
    return Copper(nets, keys, tuple(map(at, _chain([part for part in board.parts if part.ref.startswith("key-leds-")]))))


def _on_modules(design: Design, side: str, port) -> Iterator[tuple[tuple[float, float], tuple[str, str]]]:
    """The switches on a half's modules and their diodes, through the port to the half board's nets. On the rhs a module is turned by half
    a turn, and that half is seen from its other face."""
    for bay, module in design.halves[side].modules.items():
        parts, box = module_board.lay_out(module).parts, design.keyboard.bays[bay].box
        plug = next(part for part in parts if part.ref == "connector")
        half = {str(plug.nets[name]): str(port.nets[name]) for name in plug.nets}
        diodes = {str(part.nets["A"]): part for part in parts if {"A", "K"} <= part.nets.keys()}
        for part in parts:
            pressed = {str(part.nets[pin]) for pin in ("S1", "S2") if pin in part.nets}
            if len(pressed) != 2:
                continue
            (diode,) = (diodes[net] for net in pressed if net in diodes)
            (column,) = pressed - {str(diode.nets["A"])}
            y = (box.y0 + box.y1) / 2 + part.at[1] * (1 if side == "lhs" else -1)
            yield (((box.x0 + box.x1) / 2 + part.at[0]) / design.pitch[0], -y / design.pitch[1]), (half[column], half[str(diode.nets["K"])])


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

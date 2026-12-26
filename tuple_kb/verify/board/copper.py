"""The board as KiCad has it: its design rules, and the resistance on the way of the 5 V supply, worst half first."""
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory

from tuple_kb.backends import kicad
from tuple_kb.build.half_board import lay_out
from tuple_kb.core import schematic
from tuple_kb.core import values as v
from tuple_kb.core.board import Area, Board
from tuple_kb.core.check import Check, at_most
from tuple_kb.core.resolver import Design
from tuple_kb.core.signals import Jumper
from tuple_kb.verify.board import fit
from tuple_kb.verify.board.as_built import UP
from tuple_kb.verify.board.resistance import Contact, contacts, ohms, sheet

FINE, COARSE = 0.1, 0.25                # mm: the squares for tracks, and for the ground pour


def checks(design: Design) -> Iterator[Check]:
    board = lay_out(design)
    with TemporaryDirectory() as folder:
        path = Path(folder) / f"{board.name}.kicad_pcb"
        kicad.write(board, path)
        found = kicad.check(path)
        poured = kicad.poured(path)
    first = "; ".join(f"{f.rule} at {f.at[0]:.1f}, {f.at[1]:.1f}" for f in found[:3])
    yield Check("KiCad's design rules", not found,
                f"{len(found)} violations: {first}" if found else "no violation, nothing left unconnected")
    yield from fit.checks(design, board, poured)
    if "link-jack" in design.halves["lhs"].parts:
        near, far = (max(way(board, poured, side) for side in design.halves) for way in (to_the_link, to_the_leds))
        yield at_most("copper from the controller to the link's jack and back", near, v.BOARD_OHMS[0], "ohm", 3)
        yield at_most("copper from the link's jack to the worst LED and back", far, v.BOARD_OHMS[1], "ohm", 3)


def meets(board: Board, ref: str, pad: str, side: str) -> list[Contact]:
    """A part's pads of one name on the face it is soldered to, on this half."""
    part = next(p for p in board.parts if p.ref == ref)
    up = part.footprint.bodies[0][1] == "up"
    return contacts(part, pad, UP[side] if up else UP["lhs" if side == "rhs" else "rhs"])


def to_the_link(board: Board, poured: list[Area], side: str) -> float:
    """The half with the USB cable: RAW, the 5 V jumper, the fuse, the jack, and ground back to the controller."""
    jumper = schematic.jumper_place(Jumper.FIVE_VOLTS)
    way = ((schematic.RAW, ("controller", "RAW"), (jumper, "1"), FINE), (schematic.V5, (jumper, "2"), ("link-fuse", "2"), FINE),
           ("LINK-5V", ("link-fuse", "1"), ("link-jack", "5V"), FINE), (schematic.GND, ("controller", "GND"), ("link-jack", "GND"), COARSE))
    return sum(float(ohms(sheet(board, net, poured), meets(board, *a, side), [meets(board, *b, side)], step)[0])
               for net, a, b, step in way)


def to_the_leds(board: Board, poured: list[Area], side: str) -> float:
    """The other half: the jack, the fuse, then every LED with the same share of the current, and ground back."""
    leds = [part.ref for part in board.parts if part.ref.startswith("key-leds-")]
    jack = ohms(sheet(board, "LINK-5V", poured), meets(board, "link-jack", "5V", side), [meets(board, "link-fuse", "1", side)], FINE)[0]
    there, back = (ohms(sheet(board, net, poured), meets(board, *start, side), [meets(board, led, pad, side) for led in leds], step)
                   for net, start, pad, step in ((schematic.V5, ("link-fuse", "2"), "VDD", FINE),
                                                 (schematic.GND, ("link-jack", "GND"), "GND", COARSE)))
    return float(jack + (there + back).max())

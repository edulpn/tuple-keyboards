"""A board written as KiCad has it, checked by KiCad."""
from pathlib import Path
from tempfile import TemporaryDirectory

from tuple_kb.backends import kicad
from tuple_kb.core.board import Area, Board
from tuple_kb.core.check import Check


def by_kicad(board: Board) -> tuple[Check, list[Area]]:
    """Whether it passes the design rules, and its pours as KiCad filled them."""
    with TemporaryDirectory() as folder:
        path = Path(folder) / f"{board.name}.kicad_pcb"
        kicad.write(board, path)
        found, poured = kicad.check(path), kicad.poured(path)
    first = "; ".join(f"{f.rule} at {f.at[0]:.1f}, {f.at[1]:.1f}" for f in found[:3])
    return Check("KiCad's design rules", not found,
                 f"{len(found)} violations: {first}" if found else "no violation, nothing left unconnected"), poured

"""A board written as KiCad has it, checked by KiCad."""
from pathlib import Path
from tempfile import TemporaryDirectory

from tuple_kb.backends import kicad
from tuple_kb.core.board import Area, Board
from tuple_kb.core.check import Check

PRINT_TO_PAD, PRINT_TO_VIA = 0.15, 0.1          # mm. JLCPCB cuts away a print that is nearer to a pad


def by_kicad(board: Board) -> tuple[list[Check], list[Area]]:
    """Whether it passes the design rules, whether its prints are whole, and its pours as KiCad filled them."""
    with TemporaryDirectory() as folder:
        path = Path(folder) / f"{board.name}.kicad_pcb"
        kicad.write(board, path)
        found, poured, prints = kicad.check(path), kicad.poured(path), whole_prints(path)
    first = "; ".join(f"{f.rule} at {f.at[0]:.1f}, {f.at[1]:.1f}" for f in found[:3])
    return [Check("KiCad's design rules", not found,
                  f"{len(found)} violations: {first}" if found else "no violation, nothing left unconnected"),
            prints], poured


def whole_prints(path: Path) -> Check:
    crowded = kicad.crowded_prints(path, PRINT_TO_PAD, PRINT_TO_VIA)
    return Check("prints clear of pads, edges and vias", not crowded,
                 f"{len(crowded)} too near: {'; '.join(crowded[:3])}" if crowded else
                 f"{PRINT_TO_PAD} mm to every pad, hole and edge, {PRINT_TO_VIA} to every via")

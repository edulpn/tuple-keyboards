"""The half board from both sides, as KiCad draws it."""
from pathlib import Path
from tempfile import TemporaryDirectory

from tuple_kb.backends import kicad
from tuple_kb.build.half_board import lay_out
from tuple_kb.core.resolver import Design


def pictures(design: Design, folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        board = Path(work) / "board.kicad_pcb"
        kicad.write(lay_out(design), board)
        files = {side: folder / f"half-board-{side}.png" for side in ("lhs", "rhs")}
        for side, face in (("lhs", "F"), ("rhs", "B")):         # the face that is up on that half
            kicad.picture(board, face, files[side])
    return list(files.values())

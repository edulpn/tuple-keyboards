"""The boards from both sides, as KiCad draws them."""
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory

from tuple_kb.backends import kicad
from tuple_kb.build import half_board, module_board
from tuple_kb.core.board import Board
from tuple_kb.core.resolver import Design

SHAPE = 1.2                             # a picture's width by its height: a board that is less wide is drawn smaller


def pictures(designs: Sequence[Design], folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    halves = {"lhs": "F", "rhs": "B"}                           # the face that is up on that half
    found = _of("half-board", half_board.lay_out(designs[0]), halves, folder)
    for module in module_board.on_boards(designs):
        found += _of(module.id, module_board.lay_out(module), {"above": "F", "below": "B"}, folder)
    return found


def _of(name: str, laid_out: Board, faces: dict[str, str], folder: Path) -> list[Path]:
    x0, y0, x1, y1 = laid_out.outline.bounds
    wide, high = x1 - x0, y1 - y0
    with TemporaryDirectory() as work:
        board = Path(work) / "board.kicad_pcb"
        kicad.write(laid_out, board)
        files = {folder / f"{name}-{view}.png": face for view, face in faces.items()}
        for file, face in files.items():
            kicad.picture(board, face, file, zoom=min(1.0, wide / high / SHAPE))
    return list(files)

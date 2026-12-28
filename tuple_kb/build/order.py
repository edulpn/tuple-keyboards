"""What a board maker needs: one archive of Gerber and drill files per board, the same bytes every time."""
import re
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from tuple_kb.backends import kicad
from tuple_kb.build import half_board, module_board
from tuple_kb.core.board import Board
from tuple_kb.core.resolver import Design

DATED = re.compile(r"^(%TF\.CreationDate|; #@! TF\.CreationDate|; DRILL file|G04 Created by).*\n", re.MULTILINE)
JOB_DATED = re.compile(r'("CreationDate":\s*)"[^"]*"')          # the job file is JSON, and stays so
LONG_AGO = (2000, 1, 1, 0, 0, 0)


def files(designs: Sequence[Design], folder: Path) -> list[Path]:
    """For the half board and for each module's board: its KiCad file and the archive to order it with."""
    folder.mkdir(parents=True, exist_ok=True)
    boards = {f"{designs[0].keyboard.id}-half-board": half_board.lay_out(designs[0])}      # the same for all
    boards |= {module.id: module_board.lay_out(module) for module in module_board.on_boards(designs)}
    return [file for name, laid_out in boards.items() for file in _for_one(name, laid_out, folder)]


def _undated(text: str) -> str:
    return JOB_DATED.sub(r'\1"2000-01-01T00:00:00+00:00"', DATED.sub("", text))


def _for_one(name: str, laid_out: Board, folder: Path) -> tuple[Path, Path]:
    board, archive = folder / f"{name}.kicad_pcb", folder / f"{name}-gerbers.zip"
    kicad.write(laid_out, board)
    with TemporaryDirectory() as plots, ZipFile(archive, "w", ZIP_DEFLATED) as out:
        kicad.plot(board, Path(plots))
        for file in sorted(Path(plots).iterdir()):
            out.writestr(ZipInfo(file.name, LONG_AGO), _undated(file.read_text()), ZIP_DEFLATED)
    return board, archive

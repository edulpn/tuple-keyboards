"""What a board maker needs: one archive of Gerber and drill files per board, the same bytes every time."""
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from tuple_kb.backends import kicad
from tuple_kb.build.half_board import lay_out
from tuple_kb.core.resolver import Design

DATED = re.compile(r"^(%TF\.CreationDate|; #@! TF\.CreationDate|; DRILL file|G04 Created by|\s*\"CreationDate\").*\n", re.MULTILINE)
LONG_AGO = (2000, 1, 1, 0, 0, 0)


def half_board(design: Design, folder: Path) -> tuple[Path, Path]:
    """The half board's KiCad file and the archive to order it with."""
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{design.keyboard.id}-half-board"
    board, archive = folder / f"{name}.kicad_pcb", folder / f"{name}-gerbers.zip"
    kicad.write(lay_out(design), board)
    with TemporaryDirectory() as plots, ZipFile(archive, "w", ZIP_DEFLATED) as out:
        kicad.plot(board, Path(plots))
        for file in sorted(Path(plots).iterdir()):
            out.writestr(ZipInfo(file.name, LONG_AGO), DATED.sub("", file.read_text()), ZIP_DEFLATED)
    return board, archive

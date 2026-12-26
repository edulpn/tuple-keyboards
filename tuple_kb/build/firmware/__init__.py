"""A build's firmware as source files: a QMK keyboard, or a ZMK module with its configuration. Compiled by QMK's and ZMK's own tools."""
from pathlib import Path

from tuple_kb.build.firmware import qmk, zmk
from tuple_kb.core.resolver import Design

SOURCES = {"qmk": qmk.sources, "zmk": zmk.sources}


def files(design: Design, folder: Path) -> list[Path]:
    out = []
    for name, text in SOURCES[design.firmware](design).items():
        file = folder / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)
        out.append(file)
    return out

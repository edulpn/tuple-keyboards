"""The case's parts as files, each lying as it is printed: STL for the slicer, STEP to change it in a CAD program."""
from pathlib import Path

from tuple_kb.backends import cad
from tuple_kb.build import case
from tuple_kb.core.resolver import Design


def files(design: Design, folder: Path) -> list[Path]:
    halves = {side: case.parts(design, side) for side in design.halves}
    solids = {name: solid for name, solid in halves["lhs"].items() if name != "lid"}
    solids |= {f"{side} lid": half["lid"] for side, half in halves.items()}
    built = dict(zip(solids, cad.build_all(solids.values()), strict=True))
    out = []
    for side, half in halves.items():
        for name in half:
            body = built[f"{side} lid" if name == "lid" else name]
            lies = cad.on_desk(body, case.tent(design)) if name == "tub" else cad.upside_down(body)
            for kind in ("stl", "step"):
                file = folder / f"{design.keyboard.id}-{side}-{name}.{kind}"
                cad.write(cad.mirrored(lies) if side == "rhs" else lies, file)
                out.append(file)
    return out

"""The case's parts as files, each lying as it is printed: STL for the slicer, STEP to change it in a CAD program. And the
page to cut the foam by."""
from collections.abc import Sequence
from pathlib import Path

from tuple_kb.backends import cad
from tuple_kb.build import case
from tuple_kb.build.case.sheet import template
from tuple_kb.core.resolver import Design


def files(designs: Sequence[Design], folder: Path) -> list[Path]:
    """Every build has the same case but for the lids, which go by their module, and a module's own parts."""
    tent, solids, up = case.tent(designs[0]), {}, {}
    for name, solid in case.parts(designs[0], "lhs").items():
        if name != "lid":
            solids |= {(side, name): solid for side in designs[0].halves}
    for design in designs:
        for side, half in design.halves.items():
            solids[side, "-".join(["lid", *(module.id for module in half.modules.values())])] = case.parts(design, side)["lid"]
            for name, (solid, points_up) in case.prints(design, side).items():
                solids[side, name], up[side, name] = solid, points_up
    each = list(dict.fromkeys(solids.values()))                 # most are the same on both halves
    built, out = dict(zip(each, cad.build_all(each), strict=True)), []
    for (side, name), solid in solids.items():
        body = built[solid]
        if (side, name) in up:
            lies = cad.stood(body, up[side, name])
        else:
            lies = cad.on_desk(body, tent) if name == "tub" else cad.upside_down(body)
        for kind in ("stl", "step"):
            file = folder / f"{designs[0].keyboard.id}-{side}-{name}.{kind}"
            cad.write(cad.mirrored(lies) if side == "rhs" else lies, file)
            out.append(file)
    page = folder / f"{designs[0].keyboard.id}-foam.pdf"
    page.write_bytes(template(designs[0]))
    return [*out, page]

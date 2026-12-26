"""The case: both halves as they stand on the desk, and one half taken apart."""
from pathlib import Path

from shapely import affinity

from tuple_kb.backends import cad
from tuple_kb.backends.cad.picture import Thing, draw
from tuple_kb.build import case
from tuple_kb.build.case import contents
from tuple_kb.build.case.lid import in_bay
from tuple_kb.build.case.sizes import PLATE
from tuple_kb.core.geometry import key_centre
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import Prism, Solid, Step, rectangle

COLOURS = {"tub": (0.33, 0.37, 0.44), "plate": (0.85, 0.79, 0.69), "frame": (0.22, 0.25, 0.30), "lid": (0.27, 0.31, 0.37),
           "keycaps": (0.93, 0.93, 0.91), "module": (0.85, 0.45, 0.25), "half board": (0.12, 0.38, 0.25), "battery": (0.75, 0.75, 0.78)}
APART = {"tub": 0.0, "battery": 14.0, "half board": 34.0, "plate": 50.0, "frame": 74.0, "lid": 98.0, "module": 98.0}   # mm up
BETWEEN = 50.0                                  # mm between the halves


def pictures(design: Design, folder: Path) -> list[Path]:
    solids = {side: case.parts(design, side) | _seen(design, side) for side in design.halves}
    flat = {(side, name): solid for side, some in solids.items() for name, solid in some.items()
            if side == "lhs" or name in ("lid", "module")}
    built = dict(zip(flat, cad.build_all(flat.values()), strict=True))
    tent = case.tent(design)
    bodies = {side: {name: built.get((side, name)) or built["lhs", name] for name in some} for side, some in solids.items()}
    standing = {side: {name: cad.on_desk(body, tent) for name, body in some.items()} for side, some in bodies.items()}
    boards = {side: cad.gather(contents.half_board(design, side)) for side in design.halves}
    for side, board in boards.items():
        standing[side]["half board"] = cad.on_desk(board, tent)
    wide = standing["lhs"]["tub"].BoundingBox().xlen
    halves = [Thing(body, COLOURS[name], (-wide - BETWEEN / 2 if side == "lhs" else wide + BETWEEN / 2, 0, 0), mirrored=side == "rhs")
              for side, some in standing.items() for name, body in some.items()]
    inside = {"half board": boards["lhs"], "battery": cad.gather(contents.battery(design))}
    apart = [Thing(cad.on_desk(cad.moved(body, z=APART[name]), tent), COLOURS[name])
             for name, body in {**bodies["lhs"], **inside}.items() if name in APART]
    files = {folder / "case.png": (halves, (0, -1.0, 0.85)), folder / "case-front.png": (halves, (0, -1.0, 0.08)),
             folder / "case-back.png": (halves, (0, 1.0, 0.18)),
             folder / "case-apart.png": (apart, (-0.5, -1.0, 0.55))}
    for file, (things, look_from) in files.items():
        draw(things, file, look_from, zoom=1.6 if things is halves else 1.2)
    return list(files)


def _seen(design: Design, side: str) -> dict[str, Solid]:
    """Keycaps, simply shaped, and what a module shows above the lid."""
    caps = []
    for key in design.keyboard.keys:
        wide, deep = (size * pitch - (pitch - contents.KEYCAP) for size, pitch in zip((key.w, key.h), design.pitch, strict=True))
        low, high = (affinity.translate(affinity.rotate(rectangle(size, 1.0), key.rot, origin=(0, 0)), *key_centre(key, design.pitch))
                     for size in ((wide, deep), (wide - 5.5, deep - 5.0)))
        caps.append(Prism(low, PLATE + 3.5, PLATE + 12.0, top=high))
    shapes = [in_bay(design, side, shape) for module in design.halves[side].modules.values() if module.body for shape in module.body.seen]
    seen = {"keycaps": caps, "module": shapes}
    return {name: Solid(name, (Step("add", tuple(some)),), case.tent(design)) for name, some in seen.items() if some}

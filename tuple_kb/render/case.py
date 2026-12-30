"""The case: both halves as they stand on the desk, one half taken apart, and each other module in its place and cut open."""
from collections.abc import Sequence
from pathlib import Path

from shapely import affinity

from tuple_kb.backends import cad
from tuple_kb.backends.cad.picture import Thing, draw
from tuple_kb.build import case
from tuple_kb.build.case import contents
from tuple_kb.build.case.lid import in_bay
from tuple_kb.build.case.sheet import sheet
from tuple_kb.build.case.sizes import BOARD, PLATE, SHEET, UNDER_KEYS
from tuple_kb.core.geometry import key_centre
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import Prism, Solid, Step, rectangle

COLOURS = {"tub": (0.33, 0.37, 0.44), "plate": (0.85, 0.79, 0.69), "frame": (0.22, 0.25, 0.30), "lid": (0.27, 0.31, 0.37),
           "keycaps": (0.93, 0.93, 0.91), "module": (0.85, 0.45, 0.25), "half board": (0.12, 0.38, 0.25), "battery": (0.75, 0.75, 0.78),
           "metal": (0.72, 0.74, 0.78), "glass": (0.07, 0.08, 0.10), "on lid": (0.27, 0.31, 0.37),
           "cable": (0.88, 0.88, 0.86), "soft foam": (0.95, 0.64, 0.25)}
APART = {"tub": 0.0, "battery": 14.0, "soft foam": 14.0, "half board": 38.0, "plate": 54.0, "frame": 78.0, "lid": 102.0,
         "module": 102.0, "metal": 102.0, "glass": 102.0, "on lid": 102.0}        # mm up
PER_SIDE = ("lid", "module", "metal", "glass", "on lid")        # the rest is the same in both halves
BETWEEN = 50.0                                  # mm between the halves
ABOVE, FRONT, BACK, ASIDE = (0, -1.0, 0.85), (0, -1.0, 0.08), (0, 1.0, 0.18), (-0.5, -1.0, 0.55)    # where it is looked at from


def pictures(designs: Sequence[Design], folder: Path) -> list[Path]:
    """The first build's case in full, and what is different in those with other modules."""
    first, others = designs[0], {}
    known = {module.id for half in first.halves.values() for module in half.modules.values()}
    for design in designs:
        for side, half in design.halves.items():
            others |= {module.id: (design, side) for module in half.modules.values() if module.id not in known | {*others}}
    files = _whole(first, folder)
    for name, (design, side) in others.items():
        files += _with(name, design, side, folder)
    return files


def _whole(design: Design, folder: Path) -> list[Path]:
    bodies, halves = _halves(design)
    inside = {"half board": cad.gather(contents.half_board(design, "lhs")), "battery": cad.gather(contents.battery(design)),
              "soft foam": cad.gather(_soft_foam(design))}
    apart = [Thing(cad.on_desk(cad.moved(body, z=APART[name]), case.tent(design)), COLOURS[name])
             for name, body in {**bodies["lhs"], **inside}.items() if name in APART]
    files = {folder / "case.png": (halves, ABOVE), folder / "case-front.png": (halves, FRONT), folder / "case-back.png": (halves, BACK),
             folder / "case-apart.png": (apart, ASIDE)}
    for file, (things, look_from) in files.items():
        draw(things, file, look_from, zoom=1.6 if things is halves else 1.2)
    return list(files)


def _soft_foam(design: Design) -> Solid:
    low = -BOARD - UNDER_KEYS
    return Solid("soft foam", (Step("add", (Prism(sheet(design), low, low + SHEET),)),), case.tent(design))


def _with(name: str, design: Design, side: str, folder: Path) -> list[Path]:
    bodies, halves = _halves(design)
    files = {folder / f"case-{name}.png": (halves, ABOVE), folder / f"case-front-{name}.png": (halves, FRONT)}
    for file, (things, look_from) in files.items():
        draw(things, file, look_from, zoom=1.6)
    bay = design.keyboard.bays[next(bay for bay, module in design.halves[side].modules.items() if module.id == name)].box
    inside = {solid.name: cad.gather(solid) for solid in (contents.half_board(design, side), *contents.modules(design, side))}
    around = {part: body for part, body in bodies[side].items() if part in ("tub", "plate", "frame", "lid")}
    cut = folder / f"case-cut-{name}.png"
    middle = (bay.y0 + bay.y1) / 2
    draw([Thing(cad.behind(body, middle, bay.x0 - 4, bay.x1 + 12), COLOURS.get(part, COLOURS["module"]), mirrored=side == "rhs")
          for part, body in {**around, **inside}.items()], cut, FRONT, zoom=1.3)
    return [*files, cut]


def _halves(design: Design) -> tuple[dict[str, dict], list[Thing]]:
    """Each half's bodies in its own frame, and both halves on the desk."""
    solids = {side: case.parts(design, side) | _seen(design, side) for side in design.halves}
    flat = {(side, name): solid for side, some in solids.items() for name, solid in some.items()
            if side == "lhs" or name in PER_SIDE}
    built = dict(zip(flat, cad.build_all(flat.values()), strict=True))
    tent = case.tent(design)
    bodies = {side: {name: built.get((side, name)) or built["lhs", name] for name in some} for side, some in solids.items()}
    standing = {side: {name: cad.on_desk(body, tent) for name, body in some.items()} for side, some in bodies.items()}
    for side, some in standing.items():
        some["half board"] = cad.on_desk(cad.gather(contents.half_board(design, side)), tent)
    wide = standing["lhs"]["tub"].BoundingBox().xlen
    halves = [Thing(body, COLOURS[name], (-wide - BETWEEN / 2 if side == "lhs" else wide + BETWEEN / 2, 0, 0), mirrored=side == "rhs")
              for side, some in standing.items() for name, body in some.items()]
    return bodies, halves


def _seen(design: Design, side: str) -> dict[str, Solid]:
    """Keycaps, simply shaped, and what a module shows above the lid."""
    caps = []
    for key in design.keyboard.keys:
        wide, deep = (size * pitch - (pitch - contents.KEYCAP) for size, pitch in zip((key.w, key.h), design.pitch, strict=True))
        low, high = (affinity.translate(affinity.rotate(rectangle(size, 1.0), key.rot, origin=(0, 0)), *key_centre(key, design.pitch))
                     for size in ((wide, deep), (wide - 5.5, deep - 5.0)))
        caps.append(Prism(low, PLATE + 3.5, PLATE + 12.0, top=high))
    steps = {"keycaps": [Step("add", tuple(caps))]}
    for body in (module.body for module in design.halves[side].modules.values() if module.body):
        shows = {"module": [Step("add", body.seen)], "metal": [Step("add", body.metal)], "glass": [Step("add", body.glass)]}
        for part in body.prints.values():
            if part.looks_like:
                shows.setdefault({"lid": "on lid"}.get(part.looks_like, part.looks_like), []).extend(part.steps)
        steps |= {name: [Step(one.do, tuple(in_bay(design, side, shape) for shape in one.shapes)) for one in some if one.shapes]
                  for name, some in shows.items()}
    return {name: Solid(name, tuple(some), case.tent(design)) for name, some in steps.items() if some}

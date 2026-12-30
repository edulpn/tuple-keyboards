"""The case of one half: tub, plate, frame and lid. Drawn for the lhs; the rhs is printed as the mirror image.

From the desk up: the tub's floor, with a sheet of soft foam under the keys and the battery beside it, the half board hanging from the
plate, the plate's thin edge floating between foam pads on the tub's ledge and under the frame, the frame, screwed on from below, and the
lid, screwed on from above.
"""
from dataclasses import replace
from math import ceil

from tuple_kb.build.case import sizes as s
from tuple_kb.build.case.frame import frame
from tuple_kb.build.case.labels import labels
from tuple_kb.build.case.lid import in_bay, lid
from tuple_kb.build.case.outlines import plate_edge, tent, without_plate
from tuple_kb.build.case.plate import plate
from tuple_kb.build.case.ports import tunnels
from tuple_kb.build.case.screws import screws
from tuple_kb.build.case.sheet import sheet
from tuple_kb.build.case.tub import tub
from tuple_kb.core.parts import M2_INSERT, Item
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import XYZ, Cylinder, Solid, Step

__all__ = ["hardware", "inserts", "parts", "prints", "screws", "tent"]


def parts(design: Design, side: str) -> dict[str, Solid]:
    at, ports = screws(design), list(tunnels(design).values())
    return {solid.name: solid for solid in (tub(design, at, ports), plate(design, at), frame(design, at, ports),
                                              lid(design, side).cut(*labels(design, side)))}


def prints(design: Design, side: str) -> dict[str, tuple[Solid, XYZ]]:
    """What a half's modules need printed besides its lid, each in its place, and its side that is up in the printer."""
    flip = -1 if side == "rhs" else 1
    return {f"{module.id}-{name}": (Solid(name, tuple(Step(step.do, tuple(in_bay(design, side, shape) for shape in step.shapes))
                                                      for step in part.whole()), tent(design)), (part.up[0], flip * part.up[1], part.up[2]))
            for module in design.halves[side].modules.values() if module.body for name, part in module.body.prints.items()}


def inserts(design: Design, side: str) -> dict[str, list[Cylinder]]:
    """The holes that heat-set inserts fill, by the part they are in."""
    keyboard = design.keyboard
    modules = [module.body for module in design.halves[side].modules.values() if module.body]
    return {
        "plate": [Cylinder(at, s.SMALL_INSERT, 0, s.SMALL_INSERT_LONG) for at in keyboard.screws],
        "frame": [Cylinder(at, s.INSERT, s.SEAM, s.SEAM + s.INSERT_LONG) for at in screws(design)]
                 + [Cylinder(screw.at, s.SMALL_INSERT, s.LID_INSERT_TOP - s.SMALL_INSERT_LONG, s.LID_INSERT_TOP)
                    for screw in keyboard.case.lid_screws],
        "lid": [in_bay(design, side, insert) for body in modules for insert in body.inserts],
        **{f"{module.id}-{name}": [in_bay(design, side, insert) for insert in part.inserts]
           for module in design.halves[side].modules.values() if module.body for name, part in module.body.prints.items() if part.inserts},
    }


def foam(design: Design) -> float:
    """Metres of tape for one half: above and below the plate's edge and on the pillars, and a bit more."""
    case, edge = design.keyboard.case, plate_edge(design)
    free = edge.exterior.intersection(without_plate(design).buffer(s.FIT)).length
    length = 2 * (edge.exterior.length - free) + 4 * s.PILLAR * len(case.pillars)
    return ceil(length / 100 * 1.05) / 10


def soft_foam(design: Design) -> Item:
    x0, y0, x1, y1 = sheet(design).bounds
    wide, deep = (ceil(size / 10) * 10 for size in (x1 - x0, y1 - y0))
    return Item(f"soft open-cell foam sheet, {s.SHEET:g} mm thick, {wide} × {deep} mm")


def hardware(design: Design) -> list[Item]:
    """What holds one half's case together. A module's own screws come with the module."""
    keyboard, frame = design.keyboard, len(screws(design))
    return [Item("M3 × 12 countersunk screw", frame), Item("M3 heat-set insert, 5 mm wide, 4 mm long", frame),
            Item("M2 × 6 countersunk screw", len(keyboard.case.lid_screws)), Item("M2 × 5 pan head screw", len(keyboard.screws)),
            replace(M2_INSERT, count=len(keyboard.case.lid_screws) + len(keyboard.screws)),
            Item(f"closed-cell foam tape, 3 × 5 mm, sticky on one side, {foam(design):.1f} m"), soft_foam(design),
            Item("rubber foot, stick-on, 10 mm wide, about 3 mm high", len(keyboard.case.feet))]

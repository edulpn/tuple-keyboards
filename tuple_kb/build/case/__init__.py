"""The case of one half: tub, plate, frame and lid. Drawn for the lhs; the rhs is printed as the mirror image.

From the desk up: the tub's floor with the battery, the half board hanging from the plate, the plate's thin edge floating between
foam pads on the tub's ledge and under the frame, the frame, screwed on from below, and the lid, screwed on from above.
"""
from dataclasses import replace
from math import ceil

from shapely.geometry import LineString, Point

from tuple_kb.build.case import sizes as s
from tuple_kb.build.case.frame import frame
from tuple_kb.build.case.labels import labels
from tuple_kb.build.case.lid import in_bay, lid
from tuple_kb.build.case.outlines import frame_screws, plate_edge, tent, without_plate
from tuple_kb.build.case.plate import plate
from tuple_kb.build.case.ports import tunnels
from tuple_kb.build.case.tub import tub
from tuple_kb.core.parts import M2_INSERT, Item
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import XY, XYZ, Cylinder, Solid, Step

__all__ = ["hardware", "inserts", "parts", "prints", "screws", "tent"]


def screws(design: Design) -> list[XY]:
    """The frame's: clear of the ports and of the lid's screws."""
    ways = [LineString([port.start[:2], port.stop[:2]]).buffer(max(port.size[0], (port.end or port.size)[0]) / 2, cap_style="flat")
            for port in tunnels(design).values()]
    return frame_screws(design, [*ways, *(Point(screw.at).buffer(s.LID_TAB) for screw in design.keyboard.case.lid_screws)])


def parts(design: Design, side: str) -> dict[str, Solid]:
    at, ports = screws(design), list(tunnels(design).values())
    return {solid.name: solid for solid in (tub(design, at, ports), plate(design, at), frame(design, at, ports),
                                              lid(design, side).cut(*labels(design, side)))}


def prints(design: Design, side: str) -> dict[str, tuple[Solid, XYZ]]:
    """What a half's modules need printed besides its lid, each in its place, and its side that is up in the printer."""
    flip = -1 if side == "rhs" else 1
    return {f"{module.id}-{name}": (Solid(name, tuple(Step(step.do, tuple(in_bay(design, side, shape) for shape in step.shapes))
                                                      for step in part.steps), tent(design)), (part.up[0], flip * part.up[1], part.up[2]))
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
    }


def foam(design: Design) -> float:
    """Metres of tape for one half: above and below the plate's edge and on the pillars, and a bit more."""
    case, edge = design.keyboard.case, plate_edge(design)
    free = edge.exterior.intersection(without_plate(design).buffer(s.FIT)).length
    length = 2 * (edge.exterior.length - free) + 4 * s.PILLAR * len(case.pillars)
    return ceil(length / 100 * 1.05) / 10


def hardware(design: Design) -> list[Item]:
    """What holds one half's case together. A module's own screws come with the module."""
    keyboard, frame = design.keyboard, len(screws(design))
    return [Item("M3 × 12 countersunk screw", frame), Item("M3 heat-set insert, 5 mm wide, 4 mm long", frame),
            Item("M2 × 6 countersunk screw", len(keyboard.case.lid_screws)), Item("M2 × 5 pan head screw", len(keyboard.screws)),
            replace(M2_INSERT, count=len(keyboard.case.lid_screws) + len(keyboard.screws)),
            Item(f"closed-cell foam tape, 3 × 5 mm, sticky on one side, {foam(design):.1f} m"),
            Item("rubber foot, stick-on, 10 mm wide", len(keyboard.case.feet))]

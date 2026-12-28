"""The frame: it holds the plate down from above, and the lid lies in it."""
from tuple_kb.build.case import outlines as o
from tuple_kb.build.case import sizes as s
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import XY, Cylinder, Prism, Solid, Step, Tunnel


def frame(design: Design, screws: list[XY], ports: list[Tunnel]) -> Solid:
    outer, inside, lid_screws = o.outer(design), o.inside(design), [screw.at for screw in design.keyboard.case.lid_screws]
    whole = (Prism(outer, s.SEAM, s.PLATE), Prism(outer, s.PLATE, s.TOP, top=o.inset(outer, s.BEVEL)))
    lip = inside.buffer(s.LIP).difference(inside)
    under, bottom = s.TOP - s.LID, s.LID_INSERT_TOP - s.SMALL_INSERT_LONG
    top = o.lid_top(design)
    # the printer lays the upper face down first, a little wider than the rest
    edge = s.LID_SLOPE * s.EDGE / s.LID
    wider = Prism(o.inset(top, edge), s.TOP - s.EDGE, s.TOP, top=o.inset(top, edge - s.EDGE), within=o.lid_side(design, s.FIT + s.EDGE))
    below = o.lid_bottom(design).intersection(o.lid_side(design, s.FIT))
    return (Solid("frame", (Step("add", whole),), o.tent(design))
            .cut(Prism(inside, s.SEAM - 1, s.PLATE + s.PAD))
            .cut(Prism(o.opening(design), s.SEAM - 1, s.TOP + 1))
            .add(*(Cylinder(at, s.BOSS, s.SEAM, s.PLATE + s.PAD + 0.5) for at in screws),
                 *(Cylinder(at, s.SMALL_BOSS, bottom, s.TOP) for at in lid_screws)).keep(*whole)
            .cut(*(Cylinder(at, s.INSERT, s.SEAM - 1, s.SEAM + s.INSERT_DEEP) for at in screws),
                 *(Cylinder(at, s.SMALL_INSERT, 0, s.TOP + 1) for at in lid_screws),
                 *(Cylinder(at, s.LID_INSERT_WAY, s.LID_INSERT_TOP, s.TOP + 1) for at in lid_screws))
            .cut(Prism(o.lid_bottom(design), under, s.TOP, top=top, within=o.lid_side(design, s.FIT)), wider,
                 Prism(below, under - s.FIT, under), *o.lid_tabs(design))
            .add(Prism(lip, s.SEAM - s.LIP_DEEP, s.SEAM + 0.5))
            .cut(*(Cylinder(at, s.HEAD_POST + s.LIP_GAP, s.SEAM - 5, s.SEAM) for at in screws), *ports))

"""The lid over the bay and the controller. What it needs for the module in the bay comes from the module's plugin."""
from dataclasses import replace

from shapely import affinity
from shapely.geometry import Polygon, box

from tuple_kb.build.case import outlines as o
from tuple_kb.build.case import sizes as s
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import Cylinder, Prism, Shape, Solid, Step, cone


def lid(design: Design, side: str) -> Solid:
    under, screws = s.TOP - s.LID, design.keyboard.case.lid_screws
    top = o.lid_top(design).buffer(-s.FIT, join_style="mitre")
    x0, y0, _, y1 = o.lid_strip(design).bounds
    off = s.LID_SLOPE + s.FIT
    rib = box(x0, y0 + off, x0 + s.RIB, y1 - off - 1)
    body = [module.body for module in design.halves[side].modules.values() if module.body]
    pillar = _pressed_from_above(design)
    whole = Prism(o.inset(top, s.LID_SLOPE), under, s.TOP, top=top, within=o.lid_side(design))
    return (Solid("lid", (Step("add", (whole,)),), o.tent(design))
            .add(Prism(rib, s.SEAM + 0.5, under + 0.5), *(Cylinder(at, s.PILLAR, s.PAD, under + 0.5) for at in pillar))
            .add(*(in_bay(design, side, shape) for b in body for shape in b.lid_add))
            .cut(*(in_bay(design, side, shape) for b in body for shape in b.lid_cut))
            .cut(*(Cylinder(at, s.LID_SCREW, 0, s.TOP + 1) for at in screws),
                 *(cone(at, s.LID_SCREW, s.TOP - s.LID_HEAD + s.LID_SCREW, s.LID_HEAD, s.TOP) for at in screws)))


def _pressed_from_above(design: Design) -> list[tuple[float, float]]:
    """The pillars outside the bay, where nothing is between the lid and the board."""
    bay = next(iter(design.keyboard.bays.values())).box
    return [(x, y) for x, y in design.keyboard.case.pillars if not (bay.y0 < y < bay.y1)]


def in_bay(design: Design, side: str, shape: Shape) -> Shape:
    """From a module's frame, the bay's middle and the lid's top, to the half's.

    The module goes in turned by half a turn on the rhs, and the rhs's case is the mirror image of what is drawn here. The two
    together leave x as it is and turn y round."""
    x, y, _ = o.bay_middle(design)
    flip = -1 if side == "rhs" else 1

    def place(flat: Polygon | None) -> Polygon | None:
        return flat and affinity.translate(affinity.scale(flat, 1, flip, origin=(0, 0)), x, y)
    if isinstance(shape, Cylinder):
        return replace(shape, at=(x + shape.at[0], y + flip * shape.at[1]), z0=s.TOP + shape.z0, z1=s.TOP + shape.z1)
    return replace(shape, shape=place(shape.shape), top=place(shape.top), z0=s.TOP + shape.z0, z1=s.TOP + shape.z1)

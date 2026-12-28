"""The plate: it carries the switches and the board, and floats on foam pads."""
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from tuple_kb.build.case import sizes as s
from tuple_kb.build.case.outlines import edge, plate_edge, tent
from tuple_kb.build.half_board import lay_out
from tuple_kb.core.geometry import key_centre
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import THINNEST, XY, Cylinder, Prism, Solid, Step


def plate(design: Design, screws: list[XY]) -> Solid:
    around, keyboard = plate_edge(design), design.keyboard
    core = edge(design).buffer(-s.FLANGE_IN, join_style="mitre").intersection(around)       # at the free end there is no foam
    half, (wide, deep) = s.SWITCH / 2, s.CLIP_ROOM
    holes = _at_keys(design, box(-half, -half, half, half))
    clips = _at_keys(design, box(-wide / 2, -half - deep, wide / 2, half + deep))
    standing = [body.buffer(s.PART_GAP, join_style="mitre") for part in lay_out(design).parts
                if not part.ref.startswith("key-") for body in part.bodies("up")]
    core = core.difference(unary_union(standing)).buffer(-THINNEST / 2, join_style="mitre").buffer(THINNEST / 2, join_style="mitre")
    return (Solid("plate", (Step("add", (Prism(core, 0, s.PLATE), Prism(around, s.SEAM, s.PLATE))),), tent(design))
            .cut(*(Prism(hole, -1, s.PLATE + 1) for hole in holes), *(Prism(clip, -1, s.PLATE - s.CLIP) for clip in clips))
            # the printer lays the upper face down first, a little wider than the rest
            .cut(*(Prism(hole, s.PLATE - s.EDGE, s.PLATE, top=hole.buffer(s.EDGE, join_style="mitre")) for hole in holes))
            .cut(*(Prism(room, -1, s.PLATE + 1) for room in standing))
            .cut(*(Cylinder(at, s.SMALL_INSERT, -1, s.SMALL_INSERT_DEEP) for at in keyboard.screws),
                 *(Cylinder(at, s.BOSS + s.FLOAT, -1, s.PLATE + 1) for at in screws)))


def _at_keys(design: Design, shape: Polygon) -> list[Polygon]:
    return [affinity.translate(affinity.rotate(shape, key.rot, origin=(0, 0)), *key_centre(key, design.pitch))
            for key in design.keyboard.keys]

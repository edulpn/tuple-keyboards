"""What is engraved into the lid's top beside the ports, in strokes that a printer can make: a font would have thinner ones."""
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.ops import unary_union

from tuple_kb.build.case import sizes as s
from tuple_kb.build.case.outlines import lid_strip
from tuple_kb.build.case.ports import tunnels
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import XY, Prism

DEEP, STROKE = 0.4, 0.7                         # mm
WIDE, HIGH, NEXT = 2.6, 3.8, 4.3                # a letter's strokes, and the step to the next letter
LINE = 6.0                                      # from one line of text to the next
FROM_EDGE = 2.5                                 # between the text and the lid's edge
# Each stroke's corners, on a grid of 2 x 4 with its origin at the lower left. As on a stencil, no stroke goes round anything: the piece
# inside would be too small to stick to the printer's bed
_LETTERS = {
    "B": (((2, 3), (2, 3.6), (1.5, 4), (0, 4), (0, 0), (1.5, 0), (2, 0.4), (2, 1)), ((0, 2), (1.1, 2))),
    "E": (((2, 4), (0, 4), (0, 0), (2, 0)), ((0, 2), (1.6, 2))),
    "I": (((1, 0), (1, 4)),),
    "K": (((0, 0), (0, 4)), ((2, 4), (1.1, 2), (2, 0))),
    "L": (((0, 4), (0, 0), (2, 0)),),
    "N": (((0, 0), (0, 4), (2, 0), (2, 4)),),
    "O": (((0.35, 0), (0, 0.4), (0, 3.6), (0.35, 4)), ((1.65, 0), (2, 0.4), (2, 3.6), (1.65, 4))),
    "S": (((2, 4), (0, 4), (0, 2), (2, 2), (2, 0), (0, 0)),),
    "U": (((0, 4), (0, 0), (2, 0), (2, 4)),),
    "<": (((2, 3.5), (0, 2), (2, 0.5)),),
}


def labels(design: Design, side: str) -> list[Prism]:
    """The rhs's case is the mirror image of what is drawn here, so its texts are drawn mirrored."""
    ports, (_, _, x1, y1) = tunnels(design), lid_strip(design).bounds
    up = y1 - FROM_EDGE - HIGH / 2
    usb, link, switch = (ports[name].start for name in ("usb", "link", "battery switch"))
    # the arrow points to where the battery switch is on. The switch is below one of the lid's screws, which takes the place at the edge
    texts = (("USB", (usb[0], up)), ("LINK", (x1 - FROM_EDGE - _width("LINK") / 2, link[1])), ("<ON", (switch[0], up - s.LID_NOTCH / 2)),
             ("ONE USB", (x1 - FROM_EDGE - _width("ONE USB") / 2, link[1] - LINE)))     # while the two are linked
    out = []
    for text, at in texts:
        shape = _written(text) if side == "lhs" else affinity.scale(_written(text.replace("<ON", "ON>")), -1, 1, origin=(0, 0))
        out += [Prism(part, s.TOP - DEEP, s.TOP + 1) for part in _parts(affinity.translate(shape, *at))]
    return out


def _written(text: str) -> Polygon | MultiPolygon:
    """About its middle."""
    strokes = []
    for i, letter in enumerate(text):
        for line in () if letter == " " else _LETTERS["<" if letter == ">" else letter]:
            turned = [(2 - x if letter == ">" else x, y) for x, y in line]
            strokes.append(LineString([_place(i, at) for at in turned]).buffer(STROKE / 2, join_style="mitre", mitre_limit=1.1))
    return affinity.translate(unary_union(strokes), -_width(text) / 2, -HIGH / 2)


def _place(i: int, at: XY) -> XY:
    return i * NEXT + at[0] * WIDE / 2, at[1] * HIGH / 4


def _width(text: str) -> float:
    return (len(text) - 1) * NEXT + WIDE


def _parts(shape: Polygon | MultiPolygon) -> list[Polygon]:
    return list(getattr(shape, "geoms", [shape]))

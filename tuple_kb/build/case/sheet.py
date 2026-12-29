"""The sheet of soft foam under the keys, against a hollow sound, and a page to cut it out by."""
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from tuple_kb.build.case import sizes as s
from tuple_kb.build.case.outlines import inset, inside, under_keys
from tuple_kb.build.case.screws import screws
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import XY

NARROW, COARSE = 20.0, 1.5                      # mm: no strip is narrower, and what is smaller isn't cut round: scissors have to follow it
PAGE = 210.0, 279.0                             # fits on A4 and on Letter
RULER = 100.0
POINT = 72 / 25.4                               # a PDF's unit, for one mm


def sheet(design: Design) -> Polygon:
    """It goes in from above, past the ledge, and lies flat between what stands on the floor. Turned over, it fits the other half."""
    reset, pillars = design.keyboard.places["reset-button"], design.keyboard.case.pillars
    standing = [*(Point(at).buffer(s.HEAD_POST) for at in screws(design)), *(Point(at).buffer(s.PILLAR) for at in pillars),
                Point(reset.x, reset.y).buffer(s.RESET_TUBE)]
    ledge, bed = inset(inside(design), s.LEDGE_IN + s.FLOAT), under_keys(design).buffer(-s.SHEET_GAP, join_style="mitre")
    free = bed.intersection(ledge).difference(unary_union(standing).buffer(s.SHEET_GAP)).buffer(-COARSE)
    whole = free.buffer(-NARROW / 2).buffer(NARROW / 2, join_style="mitre").intersection(free)
    return max(getattr(whole, "geoms", [whole]), key=lambda part: part.area).simplify(COARSE)


def template(design: Design) -> bytes:
    """A PDF page with the sheet at its real size, and a line to measure whether the printer kept to it."""
    shape = sheet(design)
    x0, y0, x1, y1 = shape.bounds
    if x1 - x0 > PAGE[0] - 10 or y1 - y0 > PAGE[1] - 50:
        raise ValueError(f"the foam is {x1 - x0:.0f} x {y1 - y0:.0f} mm: too large for the page")
    left, low = (PAGE[0] - x1 - x0) / 2, 40 - y0
    lines = [_path([(x + left, y + low) for x, y in ring.coords[:-1]], "s") for ring in (shape.exterior, *shape.interiors)]
    start = (PAGE[0] - RULER) / 2
    lines += [_path([(start, 25), (start + RULER, 25)], "S"), *(_path([(x, 23), (x, 27)], "S") for x in (start, start + RULER))]
    words = [f"{design.keyboard.title}: soft open-cell foam, {s.SHEET:g} mm thick, one for each half. Turn it over for the other half.",
             f"The line above is {RULER:g} mm long. If it isn't, print again at 100 %, not fitted to the page."]
    text = [f"BT /F 9 Tf {start * POINT - 60:.1f} {(17 - 5 * i) * POINT:.1f} Td ({line}) Tj ET" for i, line in enumerate(words)]
    return _pdf("\n".join(["0.7 w", *lines, *text]))


def _path(points: list[XY], end: str) -> str:
    steps = [f"{x * POINT:.2f} {y * POINT:.2f} {'l' if i else 'm'}" for i, (x, y) in enumerate(points)]
    return " ".join([*steps, end])


def _pdf(drawing: str) -> bytes:
    """One page, with nothing in it but this drawing and a font that every reader has."""
    size = " ".join(f"{side * POINT:.2f}" for side in PAGE)
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {size}] /Contents 4 0 R "
               "/Resources << /Font << /F << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> >>",
               f"<< /Length {len(drawing)} >>\nstream\n{drawing}\nendstream"]
    out, at = "%PDF-1.4\n", []
    for i, body in enumerate(objects, 1):
        at.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n"
    table = "".join(f"{place:010d} 00000 n \n" for place in at)
    count = len(objects) + 1
    return (f"{out}xref\n0 {count}\n0000000000 65535 f \n{table}trailer\n<< /Size {count} /Root 1 0 R >>\n"
            f"startxref\n{len(out)}\n%%EOF\n").encode("ascii")

"""What has to touch: foam that is squeezed, a frame that lies in the tub, and a module's board that is held at its height."""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from math import pi

from shapely.geometry import Polygon, box

from tuple_kb.backends import cad
from tuple_kb.build.case import outlines
from tuple_kb.build.case.lid import in_bay
from tuple_kb.build.case.outlines import tent
from tuple_kb.build.case.sheet import sheet as foam_sheet
from tuple_kb.build.case.sizes import FLOOR, SHEET
from tuple_kb.core.check import Check
from tuple_kb.core.geometry import key_shape
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import XY, Cylinder, Prism, Solid, Step, Tent

# in mm, and not taken from sizes.py, or a mistake there would move them along
FOAM, SQUEEZED = 3.0, (0.2, 0.4)        # the tape's thickness, and by how much of it a lid or a screw has to press it together
DEEPEST = 15.0                          # how far down from the board that room is looked for
PROBE, REACHES = 1.0, 2.8               # the radius of what looks for the other side, and how far it goes
PLATE, FLANGE, BOARD = 5.0, 3.0, 1.6    # up from the half board's top: the plate's top and its edge's lower face. And the board's thickness
EDGE_IN, EVERY = 2.6, 12.0              # where the tape round the plate lies, in from the case's inside, and where it is looked at
MOST = 0.95                             # of those places: a corner may be cut off
SOCKET, TRAVEL = 1.85, 0.75             # how far a hotswap socket comes down, and how far the board does when a key is hit
LEFT, AIR = 0.3, 1.0                    # how much of its thickness the soft foam keeps at least under a socket. And where there is most
                                        # room, how much air may be left between them, besides that travel
KEYS_SHARE, CARRIED = 0.4, 0.995        # of each key's area has foam under it, and of the foam floor, at least
LIES = 0.15                             # how much the frame can be moved in the tub, to any side
POST_IN, POST_OUT, OVER = 1.7, 2.4, 0.2 # a post round its insert, and how far above the board it may end


@dataclass(frozen=True)
class Foam:
    """Where a keyboard's tape and its soft sheet lie, and the keys above that."""
    under_board: tuple[XY, ...]
    under_lid: tuple[XY, ...]
    round_plate: tuple[XY, ...]
    sheet: Polygon
    thick: float
    keys: tuple[Polygon, ...]


def places(design: Design) -> Foam:
    pillars, bay = design.keyboard.case.pillars, next(iter(design.keyboard.bays.values())).box
    line = outlines.inset(outlines.inside(design), EDGE_IN).exterior
    return Foam(tuple(pillars), tuple(at for at in pillars if not bay.y0 < at[1] < bay.y1),
                tuple(line.interpolate(far * EVERY).coords[0] for far in range(int(line.length / EVERY))),
                foam_sheet(design), SHEET, tuple(key_shape(key, design.pitch) for key in design.keyboard.keys))


def foam(bodies: Mapping[str, cad.Body], lean: Tent, at: Foam, side: str) -> Iterator[Check]:
    yield _pressed(f"{side}: foam under the board", [_gap(bodies["tub"], place, -BOARD, -1, lean) for place in at.under_board], 1.0)
    yield _pressed(f"{side}: foam under the lid's post", [_gap(bodies["lid"], place, 0.0, 1, lean) for place in at.under_lid], 1.0)
    for name, face, way in (("tub", FLANGE, -1), ("frame", PLATE, 1)):
        gaps = [_gap(bodies[name], place, face, way, lean) for place in at.round_plate if _has_plate(bodies["plate"], place, lean)]
        yield _pressed(f"{side}: foam between plate and {name}", gaps, MOST)


def sheet(tub: cad.Body, others: Mapping[str, cad.Body], lean: Tent, at: Foam, side: str) -> Iterator[Check]:
    """The soft foam under the keys. Towards the low edge the board squeezes it, but not hard, and elsewhere the sockets just miss it."""
    parts = [at.sheet.intersection(key) for key in at.keys]
    rooms = [_room(tub, _middle(part), lean) for part in parts if part.area > PROBE ** 2 * 10]
    least, most, free = min(rooms), max(rooms), SOCKET + TRAVEL + at.thick
    above = Prism(box(-outlines.FAR, -outlines.FAR, outlines.FAR, outlines.FAR), FLOOR + 0.05, outlines.FAR, on_desk=True)
    lies = Prism(at.sheet, 0.05 - BOARD - most, at.thick - BOARD - most)
    place = cad.build(Solid("place", (Step("add", (lies,)),), lean).keep(above))
    shared = [f"{name}: {volume:.1f} mm3" for name, body in {"tub": tub, **others}.items() if (volume := cad.overlap(place, body)) > 0.01]
    yield Check(f"{side}: nothing else is where the soft foam lies", not shared,
                "; ".join(shared) or f"clear of {', '.join(['tub', *others])}")
    under = cad.build(Solid("under", (Step("add", (Prism(at.sheet, -0.55 - BOARD - most, -0.05 - BOARD - most),)),), lean).keep(above))
    carried = cad.overlap(under, tub) / under.Volume()
    yield Check(f"{side}: the soft foam has floor under it", carried >= CARRIED, f"{carried:.1%} of it")
    yield Check(f"{side}: the soft foam fills the room under the keys", least >= SOCKET + LEFT * at.thick and free <= most <= free + AIR,
                f"{least:.1f} mm from board to floor where it is least, wanted {SOCKET + LEFT * at.thick:.1f}; "
                f"{most:.1f} where it is most, wanted {free:.1f} to {free + AIR:.1f}")
    covered = min(part.area / key.area for part, key in zip(parts, at.keys, strict=True))
    yield Check(f"{side}: there is soft foam under every key", covered >= KEYS_SHARE, f"{covered:.0%} of the key with the least")


def _middle(part: Polygon) -> XY:
    return (part.centroid if part.contains(part.centroid.buffer(PROBE)) else part.representative_point()).coords[0]


def _has_plate(plate: cad.Body, at: XY, lean: Tent) -> bool:
    return cad.overlap(_probe(at, FLANGE + 0.2, PLATE - 0.2, lean), plate) > 0.99 * pi * PROBE**2 * (PLATE - FLANGE - 0.4)


def _probe(at: XY, low: float, high: float, lean: Tent) -> cad.Body:
    return cad.build(Solid("probe", (Step("add", (Cylinder(at, PROBE, low, high),)),), lean))


def _gap(body: cad.Body, at: XY, face: float, way: int, lean: Tent) -> float:
    """How far it is from a face, up or down, to a part that is solid from there on."""
    filled = cad.overlap(_probe(at, *sorted((face, face + way * REACHES)), lean), body)
    return REACHES - filled / (pi * PROBE**2)


def _room(tub: cad.Body, at: XY, lean: Tent) -> float:
    """From the board down to the tub's floor, which may be thin: only what is above the desk counts."""
    above = Prism(box(-outlines.FAR, -outlines.FAR, outlines.FAR, outlines.FAR), 0, outlines.FAR, on_desk=True)
    probe = cad.build(Solid("probe", (Step("add", (Cylinder(at, PROBE, -BOARD - DEEPEST, -BOARD),)),), lean).keep(above))
    return (probe.Volume() - cad.overlap(probe, tub)) / (pi * PROBE**2)


def _pressed(what: str, gaps: list[float], share: float) -> Check:
    low, high = (FOAM * (1 - part) for part in reversed(SQUEEZED))
    good = [gap for gap in gaps if low <= gap <= high]
    found = f"{min(good or gaps):.1f} to {max(good or gaps):.1f} mm of room in {len(good)} of {len(gaps)} places"
    return Check(f"{what} is squeezed", len(good) >= share * len(gaps) > 0, f"{found}, wanted {low:.1f} to {high:.1f}")


def rings(design: Design, side: str) -> dict[str, list[Solid]]:
    """Where a module's posts have to be, right above its board, by module."""
    out = {}
    for module in design.halves[side].modules.values():
        if module.body and module.carrier and module.carrier.screws:
            low = module.body.board + OVER
            out[module.id] = [Solid("post", (Step("add", (in_bay(design, side, Cylinder(at, POST_OUT, low, low + 0.5)),)),
                                             Step("cut", (in_bay(design, side, Cylinder(at, POST_IN, low, low + 0.5)),))), tent(design))
                              for at in module.carrier.screws]
    return out


def posts(lid: cad.Body, wanted: Mapping[str, list[Solid]], side: str) -> Iterator[Check]:
    """A board under its lid is held by screws. The posts have to come down to it, or the screws pull it up as far as they like."""
    for module, some in wanted.items():
        whole = [cad.build(ring) for ring in some]
        short = sum(cad.overlap(ring, lid) < 0.95 * ring.Volume() for ring in whole)
        yield Check(f"{side}: {module}'s board is held at its height", not short, f"{len(some) - short} of {len(some)} posts end at it")

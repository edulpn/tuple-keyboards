"""The case: whether its parts can be printed, fit each other and hold what goes in."""
from collections.abc import Collection, Iterator, Mapping
from dataclasses import replace
from itertools import combinations

from shapely.geometry import box

from tuple_kb.backends import cad
from tuple_kb.build import case
from tuple_kb.build.case import contents, outlines
from tuple_kb.build.case.outlines import FAR
from tuple_kb.build.case.sizes import TOP
from tuple_kb.core.check import Check
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import THINNEST, Cylinder, Prism, Solid, Step, Tent
from tuple_kb.verify.case import rests, stands

Bodies = Mapping[str, cad.Body]
Inserts = Mapping[str, list[Cylinder]]
SHARED = 0.01                           # mm3: less than this is rounding
# these are in mm and not taken from sizes.py, or a mistake there would move them along
MOVED, ASIDE = 0.75, 0.55               # the plate, with what hangs from it: up and down between its pads, and sideways
WAYS = {"up": (0, 0, MOVED), "down": (0, 0, -MOVED), "left": (-ASIDE, 0, 0), "right": (ASIDE, 0, 0),
        "to the back": (0, ASIDE, 0), "to the front": (0, -ASIDE, 0)}
SEATED = 0.15                           # how much the lid can be moved in the frame, to any side, before the two touch
SPREADS = 0.45                          # and how much where the printer's first layers come out wider
IN_LID = 0.4                            # how much a module can be off its place, with its lid, to one side and to the front or back
HANGS = ("plate", "half board", "switches", "keycaps", "usb plug", "link plug", "switch's lever", "paper clip")
DROPS = (3.0, 8.0, 15.0)                # mm above its place, on its way in
WALL = 2.9                              # mm: round what floats in it
STEEPEST = 52.0                         # degrees from upright that prints without support: 45, and the tent on top
STICKS = 6.0                            # mm2: a smaller piece of the first layer comes loose before the next ones join it
REACH = 0.5                             # mm past the layer before, which holds itself


def checks(design: Design) -> Iterator[Check]:
    solids = {side: case.parts(design, side) for side in design.halves}
    lids = {f"{side} lid": solids[side]["lid"] for side in solids}
    first_layer = Prism(box(-FAR, -FAR, FAR, FAR), TOP - 0.1, TOP + 1)
    meet = lids | {"frame": solids["lhs"]["frame"]}
    faces = {f"{name}'s face": solid.keep(first_layer) for name, solid in meet.items()}
    wanted = solids["lhs"] | lids | faces
    built = dict(zip(wanted, cad.build_all(list(wanted.values())), strict=True))
    prints = [case.prints(design, side) for side in design.halves]
    bodies = [{name: built[name] for name in solids["lhs"]} | {"lid": built[f"{side} lid"]} for side in solids]
    inserts, inside = ([of(design, side) for side in solids] for of in (case.inserts, contents.of))
    tent, work = case.tent(design), []                          # each piece of work runs beside the others
    seams = [(_seam, built[f"{side} lid's face"], built["frame's face"], side) for side in solids]
    for side, whole, own, some, held_by in zip(design.halves, bodies, prints, inside, inserts, strict=True):
        work += [(_print, name, body, tent, side) for name, body in whole.items() if side == "lhs" or name == "lid"]
        work += [(_print, name, cad.stood(cad.build(solid), up), None, side) for name, (solid, up) in own.items()]
        modules = tuple(module.id for module in design.halves[side].modules.values())
        with_own = whole | {name: cad.build(solid) for name, (solid, _) in own.items() if name in held_by}
        work += [(_together, with_own, held_by, tent, side), (_fits, whole, some, side, (*modules, *own)),
                 (rests.foam, whole, tent, rests.places(design), side),
                 (_soft_foam, whole["tub"], [solid for solid in some if solid.name in ("cable", "battery", *modules)], tent,
                  rests.places(design), side), (rests.posts, whole["lid"], rests.rings(design, side), side)]
    yield from stands.checks(design, bodies[0].values())
    yield walls(design)
    for found in cad.side_by_side(_done, work + seams):
        yield from found


def _done(work: tuple) -> list[Check]:
    return list(work[0](*work[1:]))


def _print(name: str, body: cad.Body, tent: Tent | None, side: str) -> Iterator[Check]:
    return printed({name: body}, tent, side)


def _together(bodies: Bodies, inserts: Inserts, tent: Tent, side: str) -> Iterator[Check]:
    yield held(bodies, inserts, tent, side)
    yield seated(bodies["lid"], bodies["frame"], side)
    lying = _pairs(_aside(bodies["frame"], rests.LIES, "frame"), {"tub": bodies["tub"]})
    yield _apart(f"{side}: the frame lies in the tub with {rests.LIES:.2f} mm to spare", lying)


def _soft_foam(tub: cad.Body, others: list[Solid], tent: Tent, at: rests.Foam, side: str) -> Iterator[Check]:
    return rests.sheet(tub, {solid.name: cad.gather(solid) for solid in others}, tent, at, side)


def walls(design: Design) -> Check:
    around = outlines.outer(design)
    least = around.exterior.distance(outlines.inside(design).exterior) if around.is_valid else 0.0
    return Check("the wall is thick enough all round", least >= WALL, f"{least:.2f} mm, wanted {WALL:g}")


def _seam(lid: cad.Body, frame: cad.Body, side: str) -> Iterator[Check]:
    yield _apart(f"{side}: the first layers of lid and frame can come out {SPREADS:g} mm wider",
                 _pairs(_aside(lid, SPREADS), {"frame": frame}))


def _fits(bodies: Bodies, inside: list[Solid], side: str, modules: Collection[str]) -> Iterator[Check]:
    whole = {solid.name: cad.gather(solid) if len(solid.steps) == 1 else cad.build(solid) for solid in inside}
    return fits(bodies, whole, side, modules)


def printed(bodies: Bodies, tent: Tent | None, side: str) -> Iterator[Check]:
    """The tub stands on its floor, the other parts lie on their upper face. Without a tent they lie as they are."""
    for name, body in bodies.items():
        whole = body.isValid() and len(body.Solids()) == 1
        yield Check(f"{side}: {name} is one whole piece", whole, f"{len(body.Solids())} pieces")
        standing = body if tent is None else cad.on_desk(body, tent) if name == "tub" else cad.upside_down(body)
        over = [f"{area:.1f} mm2 at {', '.join(f'{v:.1f}' for v in at)}"
                for area, reach, at in cad.overhangs(standing, STEEPEST) if reach > REACH]
        small = [f"{area:.1f} mm2 at {x:.1f}, {y:.1f}" for area, (x, y) in cad.on_the_bed(standing) if area < STICKS]
        yield _none(f"{side}: {name} holds on to the printer's bed", small, f"no piece of the first layer is smaller than {STICKS:g} mm2")
        yield _none(f"{side}: {name} prints without supports", over, f"nothing reaches more than {REACH:g} mm past the layer before")
        hangs = [f"{area:.1f} mm2 at {', '.join(f'{v:.1f}' for v in at)}" for area, at in cad.in_the_air(standing, REACH)]
        yield _none(f"{side}: nothing of {name} starts in the air", hangs, f"each layer lies within {REACH:g} mm of the one below")
        weak = [f"for {high:.1f} mm at {', '.join(f'{v:.1f}' for v in at)}"
                for high, at in cad.thin(standing, THINNEST, alone=0.4, high=1.0)]
        yield _none(f"{side}: {name}'s walls are thick enough", weak, f"at least {THINNEST:g} mm, but for sloping edges")


def held(bodies: Bodies, inserts: Inserts, tent: Tent, side: str) -> Check:
    loose, total = [], 0
    for name, holes in inserts.items():
        for hole in holes:
            around = Solid("around", (Step("add", (replace(hole, radius=hole.radius + THINNEST),)),), tent).cut(hole)
            ring, total = cad.build(around), total + 1
            filled = cad.overlap(ring, bodies[name]) / ring.Volume()
            if filled < 0.99:
                loose.append(f"{name} at {hole.at[0]:.1f}, {hole.at[1]:.1f}: {filled:.0%}")
    return _none(f"{side}: plastic all round every insert", loose, f"{total} inserts, {THINNEST:g} mm")


def seated(lid: cad.Body, frame: cad.Body, side: str) -> Check:
    return _apart(f"{side}: the lid lies in the frame with {SEATED:.2f} mm to spare", _pairs(_aside(lid, SEATED), {"frame": frame}))


def _aside(body: cad.Body, far: float, name: str = "lid") -> Bodies:
    ways = {"left": (-far, 0), "right": (far, 0), "to the back": (0, far), "to the front": (0, -far)}
    return {f"{name}, moved {way}": cad.moved(body, *by) for way, by in ways.items()}


def fits(bodies: Bodies, inside: Bodies, side: str, modules: Collection[str] = ()) -> Iterator[Check]:
    hangs = {name: body for name, body in {**bodies, **inside}.items() if name in HANGS}
    fixed = {name: body for name, body in {**bodies, **inside}.items() if name not in hangs}
    yield _apart(f"{side}: nothing overlaps", combinations({**fixed, **hangs}.items(), 2))
    off = {f"{name}, moved": cad.moved(body, x, y) for name, body in inside.items() if name in modules
           for x in (-IN_LID, IN_LID) for y in (-IN_LID, IN_LID)}
    if off:
        yield _apart(f"{side}: the module can be {IN_LID:g} mm off its place", _pairs(off, {"frame": bodies["frame"]}))
    fixed.pop("cable", None)                                    # one below the board gives way to it
    for way, by in WAYS.items():
        moved = {name: cad.moved(body, *by) for name, body in hangs.items()}
        yield _apart(f"{side}: the plate is free to move {way} by {max(map(abs, by)):.2f} mm", _pairs(moved, fixed))
    dropping = {f"{name}, {by:g} mm up": cad.moved(hangs[name], z=by) for by in DROPS for name in hangs if name in HANGS[:2]}
    yield _apart(f"{side}: the plate goes in with the board on it", _pairs(dropping, {"tub": bodies["tub"]}))


def _pairs(some: Bodies, others: Bodies) -> list[tuple[tuple[str, cad.Body], tuple[str, cad.Body]]]:
    return [(a, b) for a in some.items() for b in others.items()]


def _apart(what: str, pairs) -> Check:
    shared = ((f"{a} and {b}", cad.overlap(one, other)) for (a, one), (b, other) in pairs)
    return _none(what, [f"{names}: {volume:.2f} mm3" for names, volume in shared if volume > SHARED], "all apart")


def _none(what: str, faults: list[str], good: str) -> Check:
    return Check(what, not faults, "; ".join(faults[:3]) or good)

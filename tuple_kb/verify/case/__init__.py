"""The case: whether its parts can be printed, fit each other and hold what goes in."""
from collections.abc import Iterator, Mapping
from dataclasses import replace
from itertools import combinations

from tuple_kb.backends import cad
from tuple_kb.build import case
from tuple_kb.build.case import contents
from tuple_kb.build.case.sizes import FIT, FLOAT, MOVES
from tuple_kb.core.check import Check
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import Cylinder, Solid, Step, Tent

Bodies = Mapping[str, cad.Body]
Inserts = Mapping[str, list[Cylinder]]
SHARED = 0.01                           # mm3: less than this is rounding
MOVED, ASIDE = 0.95 * MOVES, 0.95 * FLOAT           # the plate, with what hangs from it: up and down between its pads, and sideways
WAYS = {"up": (0, 0, MOVED), "down": (0, 0, -MOVED), "left": (-ASIDE, 0, 0), "right": (ASIDE, 0, 0),
        "to the back": (0, ASIDE, 0), "to the front": (0, -ASIDE, 0)}
SEATED = 0.75 * FIT                     # how much the lid can be moved in the frame, to any side, before the two touch
HANGS = ("plate", "half board", "keycaps", "usb plug", "link plug")
DROPS = (3.0, 8.0, 15.0)                # mm above its place, on its way in
STEEPEST = 52.0                         # degrees from upright that prints without support: 45, and the tent on top
REACH = 0.5                             # mm past the layer before: one line of plastic, which holds itself
ROUND_INSERT = 0.8                      # mm of plastic that a heat-set insert needs all round, over its whole depth


def checks(design: Design) -> Iterator[Check]:
    solids = {side: case.parts(design, side) for side in design.halves}
    lids = {f"{side} lid": solids[side]["lid"] for side in solids}
    built = dict(zip([*solids["lhs"], *lids], cad.build_all([*solids["lhs"].values(), *lids.values()]), strict=True))
    prints = [case.prints(design, side) for side in design.halves]
    bodies = [{name: built[name] for name in solids["lhs"]} | {"lid": built[f"{side} lid"]} for side in solids]
    inserts, inside = ([of(design, side) for side in solids] for of in (case.inserts, contents.of))
    for found in cad.side_by_side(_one_side, bodies, inserts, inside, [case.tent(design)] * len(solids), solids):
        yield from found
    for side, some in zip(design.halves, prints, strict=True):
        yield from printed({name: cad.stood(cad.build(solid), up) for name, (solid, up) in some.items()}, None, side) if some else ()


def _one_side(bodies: Bodies, inserts: Inserts, inside: list[Solid], tent: Tent, side: str) -> list[Check]:
    return [*printed({name: body for name, body in bodies.items() if side == "lhs" or name == "lid"}, tent, side),
            held(bodies, inserts, tent, side), seated(bodies["lid"], bodies["frame"], side),
            *fits(bodies, {solid.name: cad.gather(solid) for solid in inside}, side)]


def printed(bodies: Bodies, tent: Tent | None, side: str) -> Iterator[Check]:
    """The tub stands on its floor, the other parts lie on their upper face. Without a tent they lie as they are."""
    broken = [name for name, body in bodies.items() if not (body.isValid() and len(body.Solids()) == 1)]
    yield _none(f"{side}: each part is one whole piece", broken, ", ".join(bodies))
    for name, body in bodies.items():
        standing = body if tent is None else cad.on_desk(body, tent) if name == "tub" else cad.upside_down(body)
        over = [f"{area:.1f} mm2 at {', '.join(f'{v:.1f}' for v in at)}"
                for area, reach, at in cad.overhangs(standing, STEEPEST) if reach > REACH]
        yield _none(f"{side}: {name} prints without supports", over, f"nothing reaches more than {REACH:g} mm past the layer before")


def held(bodies: Bodies, inserts: Inserts, tent: Tent, side: str) -> Check:
    loose, total = [], 0
    for name, holes in inserts.items():
        for hole in holes:
            around = Solid("around", (Step("add", (replace(hole, radius=hole.radius + ROUND_INSERT),)),), tent).cut(hole)
            ring, total = cad.build(around), total + 1
            filled = cad.overlap(ring, bodies[name]) / ring.Volume()
            if filled < 0.99:
                loose.append(f"{name} at {hole.at[0]:.1f}, {hole.at[1]:.1f}: {filled:.0%}")
    return _none(f"{side}: plastic all round every insert", loose, f"{total} inserts, {ROUND_INSERT:g} mm")


def seated(lid: cad.Body, frame: cad.Body, side: str) -> Check:
    ways = {"left": (-SEATED, 0), "right": (SEATED, 0), "to the back": (0, SEATED), "to the front": (0, -SEATED)}
    moved = {f"lid, moved {way}": cad.moved(lid, *by) for way, by in ways.items()}
    return _apart(f"{side}: the lid lies in the frame with {SEATED:.2f} mm to spare", _pairs(moved, {"frame": frame}))


def fits(bodies: Bodies, inside: Bodies, side: str) -> Iterator[Check]:
    hangs = {name: body for name, body in {**bodies, **inside}.items() if name in HANGS}
    fixed = {name: body for name, body in {**bodies, **inside}.items() if name not in hangs}
    yield _apart(f"{side}: nothing overlaps", combinations({**fixed, **hangs}.items(), 2))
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

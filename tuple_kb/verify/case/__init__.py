"""The case: whether its parts can be printed, fit each other and hold what goes in."""
from collections.abc import Iterator, Mapping
from itertools import combinations

from tuple_kb.backends import cad
from tuple_kb.build import case
from tuple_kb.build.case import contents
from tuple_kb.build.case.sizes import MOVES
from tuple_kb.core.check import Check
from tuple_kb.core.resolver import Design

Bodies = Mapping[str, cad.Body]
SHARED = 0.01                           # mm3: less than this is rounding
MOVED = 0.95 * MOVES                    # the plate, with what hangs from it, up and down between its pads
DROPS = (3.0, 8.0, 15.0)                # mm above its place, on its way in
STEEPEST = 52.0                         # degrees from upright that prints without support: 45, and the tent on top
NARROW = 1.0                            # mm: a step this wide is one line of plastic and holds itself


def checks(design: Design) -> Iterator[Check]:
    solids = {side: case.parts(design, side) for side in design.halves}
    lids = {f"{side} lid": solids[side]["lid"] for side in solids}
    built = dict(zip([*solids["lhs"], *lids], cad.build_all([*solids["lhs"].values(), *lids.values()]), strict=True))
    for side in design.halves:
        bodies = {name: built[name] for name in solids["lhs"]} | {"lid": built[f"{side} lid"]}
        yield from printed({name: body for name, body in bodies.items() if side == "lhs" or name == "lid"}, design, side)
        yield from fits(bodies, {solid.name: cad.gather(solid) for solid in contents.of(design, side)}, side)


def printed(bodies: Bodies, design: Design, side: str) -> Iterator[Check]:
    """The tub stands on its floor, the other parts lie on their upper face."""
    broken = [name for name, body in bodies.items() if not (body.isValid() and len(body.Solids()) == 1)]
    yield _none(f"{side}: each part is one whole piece", broken, ", ".join(bodies))
    for name, body in bodies.items():
        standing = cad.on_desk(body, case.tent(design)) if name == "tub" else cad.upside_down(body)
        over = [f"{area:.1f} mm2 at {', '.join(f'{v:.1f}' for v in at)}"
                for area, width, at in cad.overhangs(standing, STEEPEST) if width > NARROW]
        yield _none(f"{side}: {name} prints without supports", over, f"nothing leans out by more than {STEEPEST:g} degrees")


def fits(bodies: Bodies, inside: Bodies, side: str) -> Iterator[Check]:
    hangs = {name: body for name, body in {**bodies, **inside}.items() if name in ("plate", "half board", "keycaps")}
    fixed = {name: body for name, body in {**bodies, **inside}.items() if name not in hangs}
    yield _apart(f"{side}: nothing overlaps", combinations({**fixed, **hangs}.items(), 2))
    for way, by in (("up", MOVED), ("down", -MOVED)):
        moved = {name: cad.raised(body, by) for name, body in hangs.items()}
        yield _apart(f"{side}: the plate is free to move {way} by {MOVED:.2f} mm", _pairs(moved, fixed))
    dropping = {f"{name}, {by:g} mm up": cad.raised(hangs[name], by) for by in DROPS for name in hangs if name != "keycaps"}
    yield _apart(f"{side}: the plate goes in with the board on it", _pairs(dropping, {"tub": bodies["tub"]}))


def _pairs(some: Bodies, others: Bodies) -> list[tuple[tuple[str, cad.Body], tuple[str, cad.Body]]]:
    return [(a, b) for a in some.items() for b in others.items()]


def _apart(what: str, pairs) -> Check:
    shared = ((f"{a} and {b}", cad.overlap(one, other)) for (a, one), (b, other) in pairs)
    return _none(what, [f"{names}: {volume:.2f} mm3" for names, volume in shared if volume > SHARED], "all apart")


def _none(what: str, faults: list[str], good: str) -> Check:
    return Check(what, not faults, "; ".join(faults[:3]) or good)

"""The case's outlines and screws, and that its checks find what is wrong."""
from dataclasses import replace

import pytest
from shapely.geometry import Point, box

from tuple_kb import registry
from tuple_kb.backends import cad
from tuple_kb.build import case
from tuple_kb.build.case import contents, files, outlines
from tuple_kb.build.case import sizes as s
from tuple_kb.build.half_board import lay_out
from tuple_kb.core.resolver import resolve
from tuple_kb.core.solids import Prism, Solid, Step
from tuple_kb.verify import case as verify


@pytest.fixture(scope="module")
def design():
    return resolve(registry.load_keyboards()["tuple58"], "wireless", registry.load_plugins())


def test_an_outline_is_moved_in():
    moved = outlines.inset(box(0, 0, 10, 20), 2)
    assert moved.equals(box(2, 2, 8, 18)) and len(moved.exterior.coords) == 5
    with pytest.raises(ValueError, match="folds over"):
        outlines.inset(box(0, 0, 10, 10).buffer(1), 3)


def test_the_frames_screws_clear_the_board_and_the_bevel(design):
    board, outer = lay_out(design).outline, outlines.outer(design)
    slope = s.BEVEL / (s.TOP - s.PLATE)
    for at in map(Point, case.screws(design)):
        assert board.distance(at) >= s.POST + s.PART_GAP - 0.05
        in_at_the_holes_end = (s.SEAM + s.INSERT_DEEP - s.PLATE) * slope
        assert outer.exterior.distance(at) - s.INSERT - in_at_the_holes_end >= 0.95


def test_a_12_mm_screw_fills_the_insert_and_stops_before_the_end():
    """Countersunk screws are measured with their head, which lies in the cone below HEAD_TOP."""
    end = s.HEAD_TOP - (s.HEAD - s.SCREW) + 12.0
    assert s.SEAM + 4.0 <= end <= s.SEAM + s.INSERT_DEEP


def test_the_pillars_foam_meets_bare_board(design):
    for at in design.keyboard.case.pillars:
        top = Point(at).buffer(s.PILLAR)
        parts = [part.ref for part in lay_out(design).parts for body in part.bodies("down") if body.intersects(top)]
        joints = [part.ref for part, pad, _ in lay_out(design).pads() if pad.drill and part.move(pad.shape()).intersects(top)]
        assert parts == joints == [], at


def block(design, name, x0, y0, x1, y1, z0, z1):
    return cad.build(Solid(name, (Step("add", (Prism(box(x0, y0, x1, y1), z0, z1),)),), case.tent(design)))


def failed(checks):
    return {check.what.split(": ", 1)[1] for check in checks if not check.ok}


def test_whatever_is_in_the_way_is_found(design):
    tub, plate = block(design, "tub", 0, 0, 50, 50, -9, -5), block(design, "plate", 0, 0, 50, 50, 0, 5)
    good = {"tub": tub, "plate": plate}
    assert failed(verify.fits(good, {}, "lhs")) == set()
    assert failed(verify.fits(good, {"battery": block(design, "battery", 5, 5, 9, 9, -5.1, -4)}, "lhs")) == {"nothing overlaps"}
    low, high = ({"battery": block(design, "battery", 5, 5, 9, 9, *z)} for z in ((-2, -0.5), (5.5, 7)))
    assert failed(verify.fits(good, low, "lhs")) == {f"the plate is free to move down by {verify.MOVED:.2f} mm"}
    assert failed(verify.fits(good, high, "lhs")) == {f"the plate is free to move up by {verify.MOVED:.2f} mm"}
    roofed = cad.build(Solid("tub", (Step("add", (Prism(box(0, 0, 50, 50), -9, -5), Prism(box(0, 0, 50, 5), 8, 9))),), case.tent(design)))
    assert failed(verify.fits(good | {"tub": roofed}, {}, "lhs")) == {"the plate goes in with the board on it"}


def test_what_cant_be_printed_is_found(design):
    lying = {"lid": block(design, "lid", 0, 0, 20, 20, 9, 11)}
    assert failed(verify.printed(lying, design, "lhs")) == set()
    table = Solid("lid", (Step("add", (Prism(box(0, 0, 20, 20), 5, 7), Prism(box(8, 8, 12, 12), 6, 11))),), case.tent(design))
    assert failed(verify.printed({"lid": cad.build(table)}, design, "lhs")) == {"lid prints without supports"}
    two = Solid("lid", (Step("add", (Prism(box(0, 0, 5, 5), 9, 11), Prism(box(8, 8, 12, 12), 9, 11))),), case.tent(design))
    assert failed(verify.printed({"lid": cad.build(two)}, design, "lhs")) == {"each part is one whole piece"}


def test_a_part_that_is_too_tall_for_the_case_is_found(design):
    """The battery socket on the upper face, where it was first."""
    half = design.halves["lhs"]
    tall = replace(half, parts={**half.parts, "battery-switch": replace(half.parts["battery-switch"], height=10.5)})
    lid = cad.build(case.parts(design, "lhs")["lid"])
    for changed, clear in ((half, True), (tall, False)):
        board = cad.gather(contents.half_board(replace(design, halves={**design.halves, "lhs": changed}), "lhs"))
        assert (cad.overlap(board, lid) < verify.SHARED) == clear


def test_the_files_lie_on_the_bed(design, tmp_path):
    written = files.files(design, tmp_path)
    assert len(written) == 2 * 4 * 2 and all(file.stat().st_size > 10_000 for file in written)
    for side in ("lhs", "rhs"):
        size = cad.size_of(tmp_path / f"tuple58-{side}-tub.step")
        assert size[2][0] == pytest.approx(0, abs=1e-3)
        assert size[0][1] - size[0][0] == pytest.approx(181.6, abs=1.5)

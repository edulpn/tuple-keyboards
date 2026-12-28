"""The check that no wall is too thin to print finds one, and leaves a sloping edge alone."""
from math import pi

import pytest
from shapely.geometry import box

pytest.importorskip("cadquery")
from tuple_kb.backends import cad  # noqa: E402
from tuple_kb.core.solids import Prism, Solid, Step, Tent, Turned, cone, rectangle  # noqa: E402


def on_the_bed(*shapes):
    return cad.build(Solid("part", (Step("add", (Prism(rectangle((20.0, 20.0)), 0.0, 2.0), *shapes)),), Tent(0.0, 0.0, 0.0)))


@pytest.mark.parametrize(("why", "shape", "found"), [
    ("a wall of 0.5 mm", Prism(rectangle((10.0, 0.5)), 1.0, 8.0), 1),
    ("a wall of 0.85 mm", Prism(rectangle((10.0, 0.85)), 1.0, 8.0), 0),
    ("a ring's rim, alone though low", Turned(box(3.0, 1.0, 3.4, 2.7)), 1),
    ("the same rim, 0.85 mm wide", Turned(box(3.0, 1.0, 3.85, 2.7)), 0),
    ("a fin beside a block", Prism(rectangle((6.0, 6.0)).union(box(2.9, -0.2, 8.0, 0.2)), 1.0, 8.0), 1),
    ("an edge that slopes by 45 degrees", cone((0.0, 0.0), 6.0, 1.0, 3.0, 4.0), 0),
])
def test_thin_walls_are_found_and_sloping_edges_are_not(why, shape, found):
    assert len(cad.thin(on_the_bed(shape), 0.8, alone=0.4, high=1.0)) == found, why


def test_a_layer_is_as_large_as_the_part_there():
    ring = on_the_bed(Turned(box(3.0, 1.0, 5.0, 6.0)))
    areas = {round(z, 1): area.area for z, area in cad._layers(ring, 0.2)}
    assert areas[1.1] == pytest.approx(400.0, rel=0.001)
    assert areas[4.1] == pytest.approx(pi * (5**2 - 3**2), rel=0.02)
    assert max(areas) == pytest.approx(5.9)


def test_what_was_done_with_the_part_before_changes_nothing():
    part = on_the_bed(Turned(box(3.0, 1.0, 3.85, 6.0)), cone((0.0, 0.0), 9.0, 1.0, 5.0, 5.0))
    before = [area.area for _, area in cad._layers(part, 0.2)]
    cad.overhangs(part, 52.0)
    assert [area.area for _, area in cad._layers(part, 0.2)] == pytest.approx(before)


@pytest.mark.parametrize("out, wanted", [(0.0, []), (0.4, [0.4]), (3.0, [3.0])])
def test_how_far_a_shelf_reaches_past_the_layer_below_is_measured(out, wanted):
    part = on_the_bed(Prism(box(0, 0, 10, 10), 0.0, 5.0), Prism(box(0, 0, 10 + out, 10), 5.0, 7.0))
    assert [round(reach, 2) for _, reach, _ in cad.overhangs(part, 52.0)] == wanted


def test_a_tip_that_hangs_down_is_found():
    """Its faces slope enough, but nothing is below it. The roof that it hangs from has nothing below it either."""
    roof = (Prism(box(-10, -10, -7, 10), 1, 10), Prism(box(-10, -10, 10, 10), 10, 12))
    tip = cone((3.0, 0.0), 0.1, 7.0, 3.1, 10.0)
    first = [min(at[2] for _, at in cad.in_the_air(on_the_bed(*shapes), 0.5)) for shapes in (roof, (*roof, tip))]
    assert first == [pytest.approx(10.1), pytest.approx(7.1, abs=0.21)]


def test_a_small_piece_on_the_bed_is_found():
    part = Solid("part", (Step("add", (Prism(rectangle((20.0, 20.0)), 0.0, 5.0), Prism(box(12.0, 0.0, 13.3, 1.0), 0.0, 5.0),
                                       Prism(box(0.0, 0.0, 13.3, 1.0), 1.0, 5.0))),),
                 Tent(0.0, 0.0, 0.0))
    assert sorted(round(area, 1) for area, _ in cad.on_the_bed(cad.build(part))) == [1.3, 400.0]

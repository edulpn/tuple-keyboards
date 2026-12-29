import pytest
from shapely.geometry import Point, Polygon, box

from tuple_kb.core import geometry as g
from tuple_kb.core.keyboard import Box, Key

MX = (19.05, 19.05)


def test_key_centre_follows_the_pitch():
    key = Key(x=2, y=-1, row=0, col=0)
    assert g.key_centre(key, MX) == pytest.approx((38.1, -19.05))
    assert g.key_centre(key, (18, 17)) == pytest.approx((36, -17))


def test_neighbouring_keys_touch_without_overlapping():
    a, b = (g.key_shape(Key(x=x, y=0, row=0, col=0), MX) for x in (0, 1))
    assert a.touches(b)
    assert a.area == pytest.approx(19.05 ** 2)


def test_rotation_is_counter_clockwise_about_the_centre():
    shape = g.key_shape(Key(x=0, y=0, row=0, col=0, rot=90, w=2), MX)
    assert shape.bounds == pytest.approx((-9.525, -19.05, 9.525, 19.05))
    tilted = g.key_shape(Key(x=0, y=0, row=0, col=0, rot=10, w=3), MX)
    right_end = max(tilted.exterior.coords, key=lambda p: p[0])
    assert right_end[1] < 0 < max(tilted.exterior.coords, key=lambda p: p[1])[0]


def test_an_outline_is_centred_in_its_box():
    shape = g.outline_in_box(((-5, -5), (5, -5), (5, 5), (-5, 5)), Box(100, 0, 120, 40))
    assert shape.bounds == pytest.approx((105, 15, 115, 25))


def test_a_rounded_corner_gets_straight_and_a_step_stays():
    rounded = box(0, 0, 60, 40).union(box(20, 0, 60, 60)).buffer(-5).buffer(5)
    plain = g.straight(rounded, 30.0)
    assert len(plain.exterior.coords) - 1 == 6 and plain.covers(rounded.buffer(-1e-6))
    assert plain.symmetric_difference(box(0, 0, 60, 40).union(box(20, 0, 60, 60))).area < 2
    assert len(g.straight(rounded, 500.0).exterior.coords) - 1 < 6


@pytest.mark.parametrize("turned", [False, True])
def test_straight_sides_never_go_inside(turned):
    shape = Point(0, 0).buffer(30).union(box(0, -10, 80, 10)).buffer(3)
    shape = Polygon(shape.exterior.coords[::-1]) if turned else shape
    for most in (0.0, 1.0, 20.0, 200.0):
        assert g.straight(shape, most).buffer(1e-6).covers(shape)


def test_sharp_outward_corners_are_cut_off_and_others_stay():
    step = Polygon([(0, 0), (40, 0), (40, 20), (20, 20), (20, 40), (0, 40)])
    cut = g.corners_cut(step, 5, keep=Point(10, 10).buffer(1))
    assert len(cut.exterior.coords) - 1 == 11 and step.area - cut.area == pytest.approx(5 * 12.5)
    assert (20, 20) in cut.exterior.coords and (0, 0) not in cut.exterior.coords
    hexagon = Polygon([(20, 0), (10, 17), (-10, 17), (-20, 0), (-10, -17), (10, -17)])
    assert g.corners_cut(hexagon, 5, keep=Point(0, 0).buffer(1)).area < hexagon.area


def test_a_cut_stays_out_of_what_it_has_to_keep():
    square, keep = box(0, 0, 40, 40), box(2, 2, 38, 38)
    cut = g.corners_cut(square, 10, keep)
    assert not keep.difference(cut).area and 0 < square.area - cut.area < 4 * 8 + 0.1
    assert g.corners_cut(square, 10, square) == square


def test_straight_sides_dont_cross_and_stop_at_four_corners():
    assert len(g.straight(Polygon([(0, 0), (30, 0), (16, 40), (14, 40)]), 1e6).exterior.coords) == 5
    comb = box(0, 0, 100, 20)
    for x in range(5, 95, 12):
        comb = comb.union(box(x, 20, x + 4, 20 + x))
    for most in (1.0, 50.0, 400.0, 1e5):
        plain = g.straight(comb, most)
        assert plain.is_valid and plain.buffer(1e-6).covers(comb)

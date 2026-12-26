import pytest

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

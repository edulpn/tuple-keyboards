"""Plain shapes become the solids they describe, on the desk too."""
from math import cos, pi, radians, tan

import pytest
from shapely.geometry import Point, box

from tuple_kb.core.solids import Cylinder, Prism, Solid, Step, Tent

pytest.importorskip("cadquery")
from tuple_kb.backends import cad  # noqa: E402

FLAT, TENTED = Tent(0.0, 0.0, 0.0), Tent(6.0, -20.0, -7.5)
BLOCK = Prism(box(0, 0, 10, 20), 0, 5)


def solid(*shapes, tent=FLAT):
    return Solid("part", (Step("add", shapes),), tent)


def volume(part):
    body = cad.build(part)
    assert body.isValid()
    return body.Volume()


def test_shapes_are_added_cut_and_kept():
    assert volume(solid(BLOCK)) == pytest.approx(1000)
    assert volume(solid(BLOCK, Prism(box(5, 0, 15, 20), 0, 5))) == pytest.approx(1500)
    assert volume(solid(BLOCK).cut(Cylinder((5, 10), 2, -1, 6))) == pytest.approx(1000 - 20 * pi)
    assert volume(solid(BLOCK).keep(Prism(box(0, 0, 10, 20), 0, 2))) == pytest.approx(400)
    assert volume(solid(Prism(box(0, 0, 10, 20).difference(box(4, 4, 6, 6)), 0, 5))) == pytest.approx(980)


def test_a_taper():
    assert volume(solid(Prism(box(0, 0, 10, 10), 0, 6, top=box(2, 2, 8, 8)))) == pytest.approx(6 / 3 * (100 + 36 + 60))


def test_what_cant_be_built_says_why():
    with pytest.raises(ValueError, match="as many corners"):
        cad.build(solid(Prism(box(0, 0, 1, 1), 0, 1, top=Point(0, 0).buffer(1))))
    with pytest.raises(ValueError, match="no holes"):
        cad.build(solid(Prism(box(0, 0, 9, 9).difference(box(1, 1, 2, 2)), 0, 1, top=box(0, 0, 9, 9))))
    with pytest.raises(ValueError, match="nothing to cut"):
        cad.build(Solid("part", (Step("cut", (BLOCK,)),), FLAT))


def test_the_desk_is_under_the_tented_half():
    """The outer edge stays on the desk, the inner side goes up, and a shape on the desk is level with it."""
    wide = solid(Prism(box(-20, 0, 80, 10), -7.5, 0), tent=TENTED)
    stands = cad.on_desk(cad.build(wide), TENTED).BoundingBox()
    assert stands.zmin == pytest.approx(0, abs=1e-6)
    assert stands.zmax == pytest.approx(100 * tan(radians(6)) * cos(radians(6)) + 7.5 * cos(radians(6)))
    level = cad.on_desk(cad.build(solid(Prism(box(0, 0, 50, 10), 0, 2.5, on_desk=True), tent=TENTED)), TENTED).BoundingBox()
    assert (level.zmin, level.zmax) == pytest.approx((0, 2.5), abs=1e-6)


def test_a_shape_ends_level_above_the_desk():
    floor = cad.build(solid(Prism(box(0, 0, 50, 10), -40, 20, floor=2.5), tent=TENTED))
    assert cad.on_desk(floor, TENTED).BoundingBox().zmax == pytest.approx(2.5, abs=1e-6)


def test_overlaps_and_files(tmp_path):
    a, b = cad.build(solid(BLOCK)), cad.build(solid(Prism(box(9, 0, 19, 20), 0, 5)))
    assert cad.overlap(a, b) == pytest.approx(100)
    assert cad.overlap(a, b.translate((5, 0, 0))) == pytest.approx(0)
    for name in ("part.stl", "part.step"):
        cad.write(a, tmp_path / name)
        assert (tmp_path / name).stat().st_size > 500

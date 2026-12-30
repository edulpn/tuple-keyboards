"""The modules that hang in the half board's opening: whether their lid goes in with the cable plugged in, as their pages say, and what
holds the dial's magnet over its sensor."""
from functools import cache
from itertools import combinations
from math import cos, dist, radians, sin

import pytest

from tuple_kb.backends import cad
from tuple_kb.build import case
from tuple_kb.build.case import contents
from tuple_kb.build.case.lid import in_bay
from tuple_kb.core.plugin import Kind
from tuple_kb.core.resolver import resolve
from tuple_kb.core.solids import Bar, Solid, Step, Tent, rectangle
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.render.case import _seen
from tuple_kb.verify.case import MOVED, printed

PLUGINS = load_plugins()
MODULES = [name for name, plugin in PLUGINS.items() if plugin.kind == Kind.MODULE and plugin.body]
BALL, DIAL, TOGGLES = "trackball-34", "dial-as5600", "switches-4"


@cache
def resolved(module):
    keyboard, name = load_keyboards()["tuple58"].with_modules("wired", {"lhs": "knob-ec11", "rhs": module})
    return resolve(keyboard, name, PLUGINS)


def in_lid(module):
    return cad.gather(next(solid for solid in contents.modules(resolved(module), "rhs") if solid.name == module))


@cache
def built(module):
    design = resolved(module)
    solids = case.parts(design, "rhs")
    return design, in_lid(module), *cad.build_all([solids["lid"], solids["frame"], contents.half_board(design, "rhs")])


def end(module, up):
    """8 mm of it are stiff and 4.4 of those inside the connector (Hirose FH12), whose contacts are 1 mm above the board."""
    design, plugin = built(module)[0], PLUGINS[module]
    x, high, out, shape = plugin.carrier.outline[0], plugin.body.board + 1.05, 0.6, rectangle((11.5, 0.3))
    bars = (Bar(shape, 0, out, (x, 0.0, high), (-1, 0, 0)),
            Bar(shape, 0, 3.6 - out, (x - out, 0.0, high), (-cos(radians(up)), 0, sin(radians(up)))))
    return cad.build(Solid("cable's end", (Step("add", tuple(in_bay(design, "rhs", bar) for bar in bars)),), case.tent(design)))


def free(module, cable, aside, up):
    _, inside, lid, frame, half = built(module)
    pairs = ((cable, half), (cable, frame), (inside, half), (lid, frame), (lid, half))
    return sum(cad.overlap(cad.moved(moving, x=aside, z=up), fixed) for moving, fixed in pairs) < 0.01


@pytest.mark.parametrize("module", [BALL, DIAL])
def test_the_lid_goes_in_with_its_cable_plugged_in(module):
    """With the cable's end stood up, level, and away from the cable's side until that is under the half board. Half a millimetre more or
    less to the side doesn't matter."""
    upright, flat = end(module, 75), end(module, 45)
    lowered = [(aside, up) for aside in (0.7, 1.2) for up in (10, 8, 7, 6, 5, 4.5, 4, 3.5, 3)]
    assert [at for at in (*lowered, (0.7, 2.5), (0.5, 2), (0.2, 1), (0, 0)) if not free(module, upright, *at)] == []
    assert cad.overlap(upright, built(module)[2]) < 0.01 and not free(module, upright, 0, 5)
    assert not any(free(module, flat, aside, 5) for aside in (0, 0.4, 0.8, 1.2))


def test_the_toggles_go_straight_down_with_their_cables_end_bent_down():
    """It has to be as steep as it goes. A flatter one meets the half board at the very end, or if the lid is held to the side."""
    steep, flat = end(TOGGLES, -85), end(TOGGLES, -60)
    assert [up for up in (10, 7, 5, 4, 3, 2, 1, 0) if not free(TOGGLES, steep, 0, up)] == []
    assert cad.overlap(steep, built(TOGGLES)[2]) < 0.01 and not free(TOGGLES, flat, 0, 0) and not free(TOGGLES, steep, 1.0, 0)


@pytest.mark.parametrize("module", MODULES)
def test_the_half_board_can_move_up_beside_every_module(module):
    """As far as the plate does between its pads. A toggle's square body once met the opening's round corner."""
    half = cad.gather(contents.half_board(resolved(module), "rhs"))
    assert cad.overlap(cad.moved(half, z=MOVED), in_lid(module)) < 0.01


@pytest.mark.parametrize("module", MODULES)
def test_the_pictures_have_what_stands_on_every_modules_lid(module):
    body, seen = PLUGINS[module].body, _seen(resolved(module), "rhs")
    assert set(seen) >= {name for name in ("metal", "glass") if getattr(body, name)} | ({"module"} if body.seen else set())


@pytest.mark.parametrize("module, part", [(name, part) for name in MODULES for part in PLUGINS[name].body.prints])
def test_every_modules_own_parts_print_without_supports(module, part):
    solid, up = case.prints(resolved(module), "rhs")[f"{module}-{part}"]
    body = cad.stood(cad.build(solid), up)
    assert [check.what for check in printed({part: body}, None, "rhs") if not check.ok] == []


def test_the_dials_magnet_is_where_its_sensor_wants_it():
    """0.5 to 3 mm over the AS5600's top and in the middle, by its data sheet, for a magnet of 6 x 2.5 mm. The chip is 1.75 mm high at
    most and 1.35 at least, and glue and print may add 0.3 mm either way."""
    plugin = PLUGINS[DIAL]
    axle = cad.build(Solid("axle", plugin.body.prints["dial-axle"].steps, Tent(0.0, 0.0, 0.0))).BoundingBox()
    (sensor,) = (part for ref, part in plugin.carrier.parts.items() if ref == "sensor")
    over = axle.zmin - plugin.body.board
    assert 0.5 <= over - 1.75 - 0.3 and over - 1.35 + 0.3 <= 3.0
    assert ((axle.xmin + axle.xmax) / 2, (axle.ymin + axle.ymax) / 2) == pytest.approx((sensor.x, sensor.y), abs=0.01)


def test_a_spanner_fits_round_each_toggles_nut():
    """8 mm across the flats and 9.24 over the corners: they turn past each other, and one of 2 mm steel goes round each from outside."""
    places = [(key.x, key.y) for key in PLUGINS[TOGGLES].keys]
    assert min(dist(one, other) for one, other in combinations(places, 2)) >= 9.24 + 0.4


def test_the_dial_stands_on_its_axles_collar():
    """1 mm over the lid by itself, and not by how it was held while the glue dried."""
    dial, axle = (cad.build(Solid(name, PLUGINS[DIAL].body.prints[name].steps, Tent(0.0, 0.0, 0.0))) for name in ("dial", "dial-axle"))
    assert cad.overlap(dial, axle) < 0.01 < 5 < cad.overlap(cad.moved(dial, z=-0.5), axle) / 0.5

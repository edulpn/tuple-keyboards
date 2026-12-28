"""The 34 mm trackball: its sensor's directions, and its body."""
from functools import cache
from itertools import pairwise
from math import cos, radians, sin
from pathlib import Path

import cadquery as cq
import pytest

from plugins.modules.trackball_34 import body
from tuple_kb.backends import cad
from tuple_kb.build import case
from tuple_kb.build.case import contents
from tuple_kb.build.case.lid import in_bay
from tuple_kb.build.module_board import lay_out
from tuple_kb.core.resolver import resolve
from tuple_kb.core.solids import Bar, Prism, Solid, Step, Tent, rectangle
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.verify.board import port

WORDS = {3: "three", 4: "four", 5: "five"}


def test_the_sensor_sees_the_ball_from_where_pixart_wants_it():
    """2.4 mm from the lens to the ball, and 3.4 mm from there to the board, by figure 5 of its data sheet. The cup holds the lens there."""
    lowest = body.AT[2] - 34.0 / 2
    (lens,) = (shape for shape in body.BODY.fills if isinstance(shape, Prism))
    assert lowest - lens.z1 == pytest.approx(2.4) and lens.z1 - body.BODY.board == pytest.approx(3.4)
    assert printed("cup-to-try").BoundingBox().zmin <= lens.z1 and body.SEAT + body.MIDDLE == pytest.approx(lens.z1)


def test_the_page_has_the_models_numbers():
    """Those that somebody measures or buys by. A wrong one costs a sensor, or a controller."""
    page = " ".join(Path(body.__file__).with_name("README.md").read_text().split())
    plugin = load_plugins()["trackball-34"]
    *_, step, peg = body.BODY.prints["bearing-gauge"].steps[0].shapes
    assert f"has to stand {peg.z1 - step.z1:.1f} mm above the round step" in page
    assert "It has to be 2.4 mm, 0.1 mm more or less" in page and -body.BALL - body.SEAT == pytest.approx(2.4)

    size = next(item.what for item in plugin.items if item.what.startswith("M2")).removesuffix(" pan head screw")
    assert f"{WORDS[len(body.CARRIER.screws)]} {size} screws, crosswise" in page

    parts = {part.ref: part for part in lay_out(plugin).parts}
    contacts, pins = ([pad.name for pad in parts[ref].footprint.pads] for ref in ("connector", "sensor"))
    assert [i for i, (one, other) in enumerate(pairwise(contacts[:22]), 1) if one == other] == [11]
    assert "no connection, except between 11 and 12" in page
    assert (contacts.index("RAW") + 1, pins[2]) == (11, "SCLK")
    assert "third pin, SCLK, against the connector's two middle contacts, 11 and 12" in page
    assert (pins[1], [i for i, name in enumerate(contacts, 1) if name == "3V3"]) == ("SDIO", [9, 14])
    assert "the second pin against the ninth and fourteenth contacts, which carry 3.3 V" in page


def test_the_balls_directions_follow_from_the_pins():
    """Seen from its back, the sensor counts up towards pin 1 and to the side of pins 9 to 16 when a mouse moves that way. Here it lies on
    its back under a ball, whose upper side moves against its lower one: the same signs, by the sensor's own directions."""
    (sensor,) = (part for part in lay_out(load_plugins()["trackball-34"]).parts if part.ref == "sensor")
    at = {pad.name: sensor.move(pad.shape()).centroid for pad in sensor.footprint.pads}
    first, last_on_its_side, across = at["+VCSEL"], at["MOTION"], at["VCP"]         # pins 1, 8 and 9
    assert across.x > last_on_its_side.x, "rolling it to the right counts up, as the computer wants"
    assert first.y < last_on_its_side.y, "and rolling it away, where y grows, counts down"


@cache
def printed(name):
    return cad.build(Solid(name, body.BODY.prints[name].steps, Tent(0.0, 0.0, 0.0)))


@cache
def sphere():
    return cq.Workplane().sphere(body.BALL).translate(body.AT).val()


def ring(turned, lifted=0.0):
    """The carrying ring, so many degrees before it is locked."""
    x, y, _ = body.AT
    return printed("carrying-ring").copy().rotate(cq.Vector(x, y, 0), cq.Vector(x, y, 1), -turned).translate(cq.Vector(0, 0, lifted))


def meets(one, other):
    return cad.overlap(one, other) > 0.01


def test_the_ball_touches_nothing_but_the_bearings_and_comes_out_by_hand():
    cup = printed("cup-to-try")
    assert all(cup.distance(sphere().translate(cq.Vector(0, 0, up))) >= body.CONE_GAP - 0.01 for up in (0, 5, 15))
    assert printed("bearing").distance(sphere()) == pytest.approx(0, abs=0.01) and not meets(printed("bearing"), sphere())
    assert not meets(printed("bearing"), cup) and not meets(printed("bearing-for-2mm-ball"), cup)


def test_a_bead_holds_the_ball_as_high_as_a_printed_bearing_does():
    x, y, z = (at + (body.BALL + body.BEAD) * to for at, to in zip(body.AT, body._towards(0.0), strict=True))
    bead = cq.Workplane().sphere(body.BEAD).translate((x, y, z)).val()
    assert bead.distance(sphere()) == pytest.approx(0, abs=0.01)
    assert cad.overlap(bead, printed("bearing-for-2mm-ball")) < 0.05 and bead.distance(printed("bearing-for-2mm-ball")) < 0.05


def test_the_ball_lies_on_the_gauge_and_every_bearing_can_be_pushed_against_it():
    """Also a bar that came out 0.25 mm too long."""
    gauge, cup = printed("bearing-gauge"), printed("cup-to-try")
    assert gauge.distance(sphere()) == pytest.approx(0, abs=0.01) and not meets(gauge, sphere()) and not meets(gauge, cup)
    for turn in body.THIRDS:
        away = cq.Vector(*body._towards(turn))
        bearing = printed("bearing").copy().rotate(cq.Vector(*body.AT), cq.Vector(*body.AT) + cq.Vector(0, 0, 1), turn)
        assert not meets(bearing.translate(away * 0.25), cup) and meets(bearing.translate(away * 0.45), cup)
        pin = cq.Solid.makeCylinder(0.7, 8.0, cq.Vector(*body.AT) + away * (body.FOOT + 0.1), away)
        assert not meets(pin, cup), "a pin reaches it from behind"


def test_a_caliper_measures_the_balls_height_from_below():
    """As the module's page says: its end on the cup's, its rod through the opening for the lens."""
    cup, (x, _, _), end = printed("cup-to-try"), body.AT, body.SEAT + body.MIDDLE
    for wide, thick in ((16.5, 4.0), (4.0, 16.5)):
        beam = cq.Workplane().box(wide, thick, 40).translate((x, 0, end - 20)).val()
        assert not meets(beam, cup) and beam.distance(cup) < 0.01
    rod = cq.Workplane().box(5.0, 2.0, 2.4).translate((x, 0, end + 1.2)).val()
    assert rod.distance(cup) > 1 and rod.distance(sphere()) == pytest.approx(0, abs=0.01) and not meets(rod, sphere())


@pytest.mark.parametrize("lifted", [8.0, 4.0, 2.0, 1.0, 0.0])
def test_the_ring_goes_in_at_the_notches(lifted):
    assert not meets(ring(body.TURN, lifted), printed("cup-to-try"))


@pytest.mark.parametrize("turned", [20.0, 10.0, 0.0])
def test_the_ring_turns_into_its_grooves_and_then_holds_the_ball(turned):
    assert not meets(ring(turned), printed("cup-to-try")), "it turns freely"
    assert meets(ring(turned, 1.0), printed("cup-to-try")), "and no longer comes out"
    assert not meets(ring(turned), sphere()) and meets(ring(turned), sphere().translate(cq.Vector(0, 0, 2.0)))


def test_the_lid_goes_in_with_its_cable_plugged_in():
    """As the module's page says: with the cable's end stood up, level, and away from the cable's side until that is under the half board.
    Half a millimetre more or less to the side doesn't matter."""
    design = resolve(load_keyboards()["tuple58"], "wired-trackball", load_plugins())
    solids, tent = case.parts(design, "rhs"), case.tent(design)
    sensor = cad.gather(next(solid for solid in contents.modules(design, "rhs") if solid.name == "trackball-34"))
    lid, frame, half = cad.build_all([solids["lid"], solids["frame"], contents.half_board(design, "rhs")])

    def end(up):
        """8 mm of it are stiff and 4.4 of those inside the connector (Hirose FH12), whose contacts are 1 mm above the board."""
        x, high, out, shape = body.CARRIER.outline[0], body.BODY.board + 1.05, 0.6, rectangle((11.5, 0.3))
        bars = (Bar(shape, 0, out, (x, 0.0, high), (-1, 0, 0)),
                Bar(shape, 0, 3.6 - out, (x - out, 0.0, high), (-cos(radians(up)), 0, sin(radians(up)))))
        return cad.build(Solid("cable's end", (Step("add", tuple(in_bay(design, "rhs", bar) for bar in bars)),), tent))

    def free(cable, aside, up):
        pairs = ((cable, half), (cable, frame), (sensor, half), (lid, frame), (lid, half))
        return sum(cad.overlap(cad.moved(moving, x=aside, z=up), fixed) for moving, fixed in pairs) < 0.01
    upright, flat = end(75), end(45)
    lowered = [(aside, up) for aside in (0.7, 1.2) for up in (10, 8, 7, 6, 5, 4.5, 4, 3.5, 3)]
    assert [at for at in (*lowered, (0.7, 2.5), (0.5, 2), (0.2, 1), (0, 0)) if not free(upright, *at)] == []
    assert cad.overlap(upright, lid) < 0.01 and not free(upright, 0, 5)
    assert not any(free(flat, aside, 5) for aside in (0, 0.4, 0.8, 1.2))


def test_the_cable_is_long_enough_and_folds_away_in_the_room_kept_for_it():
    """Over the half board to the opening, down, under the board to the left, and back into the sensor's board."""
    _, down, under = (shape.shape.bounds + (shape.z0, shape.z1) for shape in body.BODY.cable)
    plug = next(part.at[0] for part in lay_out(load_plugins()["trackball-34"]).parts if part.ref == "connector")
    start, falls = -17.3, down[5] - (under[4] + under[5]) / 2

    def length(fold):
        return down[2] - start + falls + (down[2] - fold) + (plug - fold) + 2.0           # the turn
    assert length(plug - port.STIFF) + port.SLACK < port.CABLE < length(under[0] + 1)

"""The 34 mm trackball: its QMK driver, run on the computer against a simulated sensor, and its body."""
import random
import subprocess
from functools import cache
from pathlib import Path

import cadquery as cq
import pytest
from shapely.geometry import box

from plugins.modules.trackball_34 import body
from plugins.modules.trackball_34.firmware import CPI, STEP
from tuple_kb.backends import cad
from tuple_kb.build import case
from tuple_kb.build.case import contents
from tuple_kb.build.case.lid import in_bay
from tuple_kb.build.firmware import common, qmk
from tuple_kb.build.module_board import lay_out
from tuple_kb.core.resolver import resolve
from tuple_kb.core.solids import Prism, Solid, Step, Tent
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.verify.board import port

SENSOR = Path(__file__).parent / "sensor"
TURN = -1                                                   # the module is on the rhs, turned by half a turn


@pytest.fixture(scope="module")
def sources():
    design = resolve(load_keyboards()["tuple58"], "wired-trackball", load_plugins())
    files = {Path(name).name: text for name, text in qmk.sources(design).items() if "keymaps" not in name}
    fn = [layer.name for layer in common.layers(design)].index("fn")
    return files["config.h"] + f"#define FN_LAYER {fn}\n", files["wired_trackball.c"]


@pytest.fixture(scope="module")
def ball(sources, tmp_path_factory):
    return built(*sources, tmp_path_factory.mktemp("driver"))


def built(config, code, folder):
    (folder / "config.h").write_text(config)
    (folder / "driver.c").write_text(code)
    subprocess.run(["gcc", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-I", folder, "-I", SENSOR, "-o", folder / "ball",
                    folder / "driver.c", SENSOR / "sensor.c"], check=True, timeout=60)
    return folder / "ball"


def told(program, *lines):
    """What the driver says of the sensor after its start, and every report that gets to the computer."""
    done = subprocess.run([program], input="\n".join(lines), capture_output=True, text=True, timeout=60)
    first, *reports = done.stdout.splitlines()
    return first, [tuple(map(int, line.split())) for line in reports] if done.returncode == 0 else reports


def test_the_sensor_is_set_up(ball):
    first, _ = told(ball)
    assert first == f"cpi {CPI} in the sensor {CPI}, page 0, performance 13, mouse layer 1"


def test_nothing_gets_lost_between_the_halves(ball):
    """The halves look at their own pace, and the ball goes far enough for the counts to go round their 16 bits."""
    dice, lines, moved = random.Random(1), ["move 1 1", "look", "send"], [0, 0]
    for _ in range(8000):
        what = dice.random()
        if what < 0.4:
            x, y = dice.randint(-100, 200), dice.randint(-200, 100)
            moved = [moved[0] + x, moved[1] + y]
            lines += [f"move {x} {y}", "look"]
        else:
            lines.append("look" if what < 0.6 else "send")
    _, reports = told(ball, *lines, "look", "send")
    assert abs(moved[0]) > 2 ** 16 and abs(moved[1]) > 2 ** 16
    assert [sum(report[i] for report in reports) for i in (0, 1)] == [TURN * way for way in moved]
    assert all(report[2:] == (0, 0) for report in reports)


@pytest.mark.parametrize("x, y", [(1, 0), (0, 1), (-1, 0), (0, -1), (2047, -2048), (-2048, 2047), (255, 256), (-256, -257)])
def test_every_size_of_movement_arrives(ball, x, y):
    _, reports = told(ball, "move 5 5", "look", "send", f"move {x} {y}", "look", "send", "send")
    assert reports[1:] == [(TURN * x, TURN * y, 0, 0), (0, 0, 0, 0)]


@pytest.mark.parametrize("meanwhile", [("look", "send"), ()], ids=["still", "moving"])
def test_a_half_that_restarts_doesnt_throw_the_pointer(ball, meanwhile):
    """Also when the ball moves at once, so that the other half never sees it at 0, 0."""
    far = ["move 2000 900", "look", "send"] * 2
    _, reports = told(ball, *far, "restart", *meanwhile, "move 7 7", "look", "send", "move 1 2", "look", "send")
    assert reports[-1] == (TURN * 1, TURN * 2, 0, 0) and set(reports[2:-1]) == {(0, 0, 0, 0)}


def test_a_long_silence_doesnt_scroll_the_wrong_way(ball):
    """The link can fail while the ball rolls on. What piles up is dropped, and not sent as a jump."""
    _, reports = told(ball, "move 1 1", "look", "send", "fn 1", *["move 0 2000", "look"] * 5, "send", f"move 0 {STEP}", "look", "send")
    assert reports[1:] == [(0, 0, 0, 0), (0, 0, 0, -TURN)]


def test_the_ball_scrolls_while_fn_is_held(ball):
    """Towards you is down, and what is less than a step waits for the rest of it."""
    down, right = TURN * STEP // 4, TURN * STEP // 4
    lines = ["move 1 1", "look", "send", "fn 1", *[f"move {right} {down}", "look", "send"] * 9]
    _, reports = told(ball, *lines, "fn 0", "move 3 0", "look", "send")
    assert [sum(report[i] for report in reports[:-1]) for i in range(4)] == [0, 0, 2, -2]
    assert reports[-1] == (TURN * 3, 0, 0, 0)


@pytest.mark.parametrize("old, new, found", [
    ("#define HALF_CLOCK 2", "#define HALF_CLOCK 1", "half a clock is too short"),
    ("    trackball_settings(true);\n    trackball_write(0x2D", "    trackball_write(0x2D", "a setting without the clock for it"),
    ("    wait_us(300);\n", "    wait_us(100);\n", "a setting before its clock runs"),
    ("    wait_ms(50);\n", "    wait_ms(5);\n", "talking to a sensor that is still starting"),
    ("    wait_us(12);\n", "", "the chip select ends a write too soon"),
    ("    wait_us(32);\n", "    wait_us(5);\n", "too soon after a write"),
    ("    wait_us(6);\n", "", "reading before the sensor has the answer"),
    ("!= 0x3E", "!= 0x3F", "the driver doesn't find the sensor"),
])
def test_a_driver_that_rushes_the_sensor_is_found(sources, tmp_path, old, new, found):
    config, code = sources
    assert code.count(old) == 1
    first, _ = told(built(config, code.replace(old, new), tmp_path))
    assert found in first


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


@pytest.mark.parametrize("lifted", [8.0, 4.0, 2.0, 1.0, 0.0])
def test_the_ring_goes_in_at_the_notches(lifted):
    assert not meets(ring(body.TURN, lifted), printed("cup-to-try"))


@pytest.mark.parametrize("turned", [20.0, 10.0, 0.0])
def test_the_ring_turns_into_its_grooves_and_then_holds_the_ball(turned):
    assert not meets(ring(turned), printed("cup-to-try")), "it turns freely"
    assert meets(ring(turned, 1.0), printed("cup-to-try")), "and no longer comes out"
    assert not meets(ring(turned), sphere()) and meets(ring(turned), sphere().translate(cq.Vector(0, 0, 2.0)))


def test_the_lid_goes_in_with_its_cable_plugged_in():
    """As the module's page says: away from the cable and a little tilted, then level. Straight down, the cable's end is in the way."""
    design = resolve(load_keyboards()["tuple58"], "wired-trackball", load_plugins())
    x0, *_ = body.CARRIER.outline
    sensor = next(solid for solid in contents.modules(design, "rhs") if solid.name == "trackball-34")
    # 2 mm of it stiff outside the connector, whose contacts are 1 mm above the board
    end = in_bay(design, "rhs", Prism(box(x0 - 2, -5.75, x0, 5.75), body.BODY.board + 0.9, body.BODY.board + 1.2))
    end = Solid("cable's end", (Step("add", (end,)),), case.tent(design))
    solids = case.parts(design, "rhs")
    lid, frame, half = cad.build_all([solids["lid"], solids["frame"], contents.half_board(design, "rhs")])
    pairs = [(cad.gather(sensor), half), (cad.build(end), half), (lid, frame)]
    middle = cq.Vector(pairs[0][0].Center().x, 0, -9)               # of the sensor's board

    def meets_at(away, up, tilt):
        return sum(cad.overlap(moving.rotate(middle, middle + cq.Vector(0, 1, 0), -tilt).moved(cq.Location(cq.Vector(away, 0, up))), fixed)
                   for moving, fixed in pairs)
    assert [round(meets_at(*at), 1) for at in ((1.4, 9, 3), (1.4, 7, 3), (0.9, 6.2, 3), (0.5, 5.7, 0), (0, 4, 0))] == [0] * 5
    assert meets_at(0, 7, 0) > 1


def test_the_cable_is_long_enough_and_folds_away_in_the_room_kept_for_it():
    """Over the half board to the opening, down, under the board to the left, and back into the sensor's board."""
    _, down, under = (shape.shape.bounds + (shape.z0, shape.z1) for shape in body.BODY.cable)
    plug = next(part.at[0] for part in lay_out(load_plugins()["trackball-34"]).parts if part.ref == "connector")
    start, falls = -17.3, down[5] - (under[4] + under[5]) / 2

    def length(fold):
        return down[2] - start + falls + (down[2] - fold) + (plug - fold) + 2.0           # the turn
    assert length(plug - port.STIFF) + port.SLACK < port.CABLE < length(under[0] + 1)

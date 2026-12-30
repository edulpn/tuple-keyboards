"""The code of the modules, run on the computer: against simulated ones, and between two halves under QMK and under ZMK."""
import math
import random
import re
import shutil
import subprocess
from functools import cache
from pathlib import Path

import pytest

from plugins.lighting import sk6812_mini_e as LIGHTING
from tuple_kb.build.firmware import common, keycodes, modules
from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins

BENCH = Path(__file__).parent / "modules"
OWN = Path(__file__).parents[1] / "plugins/modules/own_controller/controller"          # the code for a module's own controller
STRICT = ("gcc", "-std=gnu11", "-g", "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter", "-fsanitize=address,undefined",
          "-fno-sanitize-recover=all")
STEP, SPEED, FN, SYSTEM = 128, 0.5, 2, 4        # of the trackball: counts per step of scrolling, dots per count. And the layers' bits
MODULE = ("module.c", "ball.c", "pad.c", "oled.c", "chips.c")
OURS = ("qmk/half", "qmk/p", "zmk/central", "zmk/hold", "zmk/knob", "zmk/module", "zmk/p", "zmk/show", "zmk/stay", "zmk/tell",
        "zmk/wheel")                       # not the tests' own
BALL, PAD, KNOB, SCREEN, FOUR, NONE = "trackball-34", "trackpad-tps43", "knob-ec11", "knob-oled", "keys-choc4", "none"
SWITCHES, LARGE, SLIDERS, DIAL, TOUCH = "switches-4", "screen-13", "sliders-4", "dial-as5600", "own-controller"
KEYS = {name: int(code.removeprefix("QK_KB_")) + 0x7E00 for name, (code, _) in keycodes._OTHER.items() if name.startswith("Ptr")}


@cache
def settings(build):
    """What the generator writes for it, whatever its modules are."""
    return modules.sources(resolve(load_keyboards()["tuple58"], build, load_plugins()), "")["modules/modules.c"]


@cache
def first_key(module):
    """Of all that the modules have, one after the other."""
    return common.keys_on_modules(resolve(load_keyboards()["tuple58"], "wired", load_plugins())).index(module)


@cache
def sizes():
    """Of the matrix, as the generator gives them to QMK."""
    design = resolve(load_keyboards()["tuple58"], "wired", load_plugins())
    return f"-DMATRIX_COLS={common.columns(design)}", f"-DMODULE_KEYS={len(common.keys_on_modules(design))}"


def compiled(folder, name, says, mains, change=lambda name, text: text, includes=(BENCH / "qmk",), defines=()):
    """A program from the modules' code, these settings and a test's own files."""
    shutil.copytree(modules.CODE, folder / "code", ignore=shutil.ignore_patterns("__pycache__", "*.py"))
    (folder / "code/modules.c").write_text(says)
    for file in (folder / "code").glob("*/*.c"):
        file.write_text(change(file.name, file.read_text()))
    ours = [*(folder / "code/core").glob("*.c"), folder / "code/modules.c"]
    ours += [folder / "code" / main if main.startswith(OURS) else BENCH / main for main in mains]
    ours.append(BENCH / "own_module.c")
    where = (folder / "code", folder / "code/core", BENCH, OWN, *includes)
    subprocess.run([*STRICT, *sizes(), *defines, *(f"-I{path}" for path in where), "-o", folder / name, *ours], check=True, timeout=60)
    return folder / name


def bench(folder, says, module, change=lambda name, text: text):
    program = compiled(folder, "bench", says, ("bench.c", "port.c", *MODULE), change)

    def run(*commands, side="rhs", module=module):
        done = subprocess.run([program, side, module], input="\n".join(commands) + "\n", capture_output=True, text=True, timeout=60)
        assert not done.stderr, done.stderr
        return [numbers(line) if line[0] in "-0123456789" else line for line in done.stdout.splitlines()]
    return run


def numbers(line):
    return [int(one) for one in line.split()]


def with_(says, **values):
    for name, value in values.items():
        says, count = re.subn(rf"\.{name} = [^,]*,", f".{name} = {value},", says)
        assert count
    return says


# ---- the trackball's sensor

@pytest.fixture(scope="module")
def ball(tmp_path_factory):
    return bench(tmp_path_factory.mktemp("ball"), settings("wired"), BALL)


READY = "run 1000"


def test_the_trackballs_sensor_is_set_up_and_never_rests(ball):
    (performance,), (cpi,) = ball(READY, "get 0x11", "get 0x85")
    assert (performance, cpi * 200) == (0xFD, 1600)


def test_on_battery_it_rests_after_8_seconds(tmp_path):
    """In three stages. However long it was left alone, the first movement comes at most 0.1 s late."""
    run = bench(tmp_path, settings("wireless"), BALL)
    (looks,), *stages = run(READY, "get 0x11", *(f"get {address}" for address in range(0x1B, 0x21)))
    after, often, first, less_often, second, seldom = (stage[0] for stage in stages)
    assert (looks, after * 32, often * 10) == (0x0D, 8000, 20)
    assert (f"after {after * 32 // 1000} s, in three stages: it still looks every {often * 10} ms for more than a minute, then every "
            f"{less_often * 10} ms, and after ten minutes every {seldom * 10} ms") in PAGE
    assert first * 16 * often * 10 > 60_000 and second * 128 * less_often * 10 > 300_000 and often < less_often < seldom <= 10


def test_a_loose_cable_doesnt_move_the_pointer(ball):
    assert ball(READY, "loose", "run 3000", "pointer") == [[0] * 5]


@pytest.mark.parametrize("side, way", [("lhs", -1), ("rhs", 1)])
@pytest.mark.parametrize("x, y", [(1, 0), (0, 1), (-1, 0), (0, -1), (2047, -2047), (255, 256), (-256, -257)])
def test_every_size_of_movement_arrives(ball, side, way, x, y):
    """The sensor is upside down, and on the rhs the module is as well."""
    assert ball(READY, f"move {x} {y}", "run 20", "pointer", side=side) == [[way * x, way * y, 0, 0, 0]]


def test_no_movement_gets_lost(ball):
    """It goes far enough for the counts to go round their 16 bits."""
    dice, commands, moved = random.Random(1), [], [0, 0]
    for _ in range(3000):
        x, y = dice.randint(-100, 200), dice.randint(-200, 100)
        moved = [moved[0] + x, moved[1] + y]
        commands += [f"move {x} {y}", f"run {dice.randint(0, 20)}"]
    (said,) = ball(READY, *commands, "run 100", "pointer")
    assert abs(moved[0]) > 2 ** 16
    assert [(one + 2 ** 15) % 2 ** 16 - 2 ** 15 for one in moved] == said[:2]


def test_a_trackball_that_lost_its_power_is_set_up_again(ball):
    (lost,), (found,), moved = ball(READY, "power", "get 0x11", "run 3000", "get 0x11", "move 5 6", "run 20", "pointer")
    assert (lost, found, moved[:2]) == (0, 0xFD, [5, 6])


def test_a_module_that_answers_late_still_starts(ball):
    nothing, moved = ball("unplug", "run 3000", "pointer", "plug", "run 2000", "move 3 4", "run 20", "pointer")
    assert nothing == [0] * 5 and moved[:2] == [3, 4]


def test_the_sensor_sleeps_with_the_keyboard(ball):
    """Its supply goes off then, so nothing may feed it through a pin that is still driven."""
    assert ball(READY, "fed", "sleep", "get 0x3B", "rest", "fed") == [[6], [0xE7], [0xFFFF], [0]]
    before, after = ball("unplug", "run 100", "fed", "sleep", "fed")         # while it looks for one
    assert before[0] and after == [0]


def test_the_trackpad_isnt_fed_while_the_keyboard_sleeps(pad):
    assert pad(READY, "fed", "sleep", "rest", "fed") == [[1], [0xFFFF], [0]]


def test_two_fingers_that_dont_scroll_yet_move_nothing(pad):
    assert pad(READY, "pad 0 0 2 30 40", "run 20", "pointer") == [[0] * 5]


def test_the_trackpad_looks_after_itself(pad):
    """Its watchdog and its own calibration are on, and a palm is no finger."""
    (control,), (palm,), *looks = pad(READY, "get 0x58E", "get 0x669", "get 0x57A", "get 0x57B", "get 0x57C", "get 0x57D")
    assert control & 0x24 == 0x24 and palm == 0x08 and looks == [[0], [10], [0], [10]]      # and every 10 ms


def test_nothing_runs_while_nothing_moves(ball):
    still, moving = ball(READY, "rest", "move 1 1", "rest")
    assert still == [0xFFFF] and moving[0] <= 8


@pytest.mark.parametrize("old, new, found", [
    ("#define HALF_CLOCK 2 ", "#define HALF_CLOCK 1 ", "half a clock is too short"),
    ("    take_settings(true);\n    write(0x2D", "    write(0x2D", "a setting without the clock for it"),
    ("    port_wait_us(300);\n", "    port_wait_us(100);\n", "a setting before its clock runs"),
    ("#define STARTS_MS 200 ", "#define STARTS_MS 50 ", "talking to a sensor that is still starting"),
    ("    port_wait_us(12);\n", "", "the chip select ends a write too soon"),
    ("    port_wait_us(32);\n", "    port_wait_us(5);\n", "too soon after a write"),
    ("    port_wait_us(6);\n", "", "reading before the sensor has the answer"),
    ("    port_input(DATA_OUT);\n", "", "both ends drive the line"),
])
def test_a_driver_that_rushes_the_sensor_is_found(tmp_path, old, new, found):
    def change(name, text):
        assert name != "pmw3610.c" or text.count(old) == 1
        return text.replace(old, new) if name == "pmw3610.c" else text
    assert found in bench(tmp_path, settings("wired"), BALL, change)(READY, "move 1 1", "run 20", "pointer")[-1]


# ---- the trackpad

@pytest.fixture(scope="module")
def pad(tmp_path_factory):
    return bench(tmp_path_factory.mktemp("pad"), settings("wired"), PAD)


def test_the_trackpad_moves_taps_and_scrolls(pad):
    """It scrolls in quarters of a step, of 90 counts. On the rhs all of it is turned."""
    said = pad(READY, "pad 0 0 1 -12 7", "run 20", "pointer", "pad 1 0 0 0 0", "run 20", "pointer", "run 100", "pointer", "pad 0 1 0 0 0",
               "run 20", "pointer", "run 100", "pointer", "pad 0 2 2 0 -100", "run 20", "pad 0 2 2 180 -80", "run 20", "pointer")
    assert said == [[12, -7, 0, 0, 0], [12, -7, 0, 0, 1], [12, -7, 0, 0, 0], [12, -7, 0, 0, 2], [12, -7, 0, 0, 0], [12, -7, -8, -8, 0]]


def test_a_tap_is_a_click_of_60_ms(pad):
    """Long enough for every computer, and over before the next one."""
    assert [said[4] for said in pad(READY, "pad 1 0 0 0 0", "run 55", "pointer", "run 20", "pointer")] == [1, 0]


def test_a_finger_that_rests_doesnt_drag(pad, tmp_path):
    """Only taps are on, with one finger and with two, and scrolling."""
    assert pad(READY, "get 0x6B7", "get 0x6B8") == [[1], [3]]
    assert bench(tmp_path, with_(settings("wired"), taps="false"), PAD)(READY, "get 0x6B7", "get 0x6B8") == [[0], [2]]


def test_a_trackpad_that_lost_its_power_is_set_up_again(pad):
    lost, (settled,), moved = pad(READY, "pad 1 0 1 0 0", "run 20", "power", "run 500", "pointer", "get 0x58E", "pad 0 0 1 -3 -4", "run 20",
                                  "pointer")
    assert lost[4] == 0 and settled & 0x40 and moved[:2] == [3, 4]


# ---- which module it is, and those without a sensor

LINES = ("GPIO1", "GPIO2", "SCLK", "MOSI", "MISO", "CS")
IN_READING_ORDER = ("GPIO2", "SCLK", "MOSI", "GPIO1")               # the four keys' lines, as the module lies on the lhs
CLICK = 2                                                           # changes of the knob's contacts


def press(line, what="press"):
    return f"{what} {LINES.index(line)}"


@pytest.fixture(scope="module")
def any_module(tmp_path_factory):
    """The same program for every module, which is what a firmware is."""
    return bench(tmp_path_factory.mktemp("any"), settings("wired"), NONE)


@pytest.fixture(scope="module")
def qmk_half(tmp_path_factory):
    folder = tmp_path_factory.mktemp("qmk-half")
    program = compiled(folder, "matrix", settings("wired"), ("qmk/half.c", "qmk/port.c", "qmk/matrix.c", "qmk/i2c.c", *MODULE))

    def run(*commands, side="lhs", module=NONE):
        done = subprocess.run([program, side, module], input="\n".join(commands) + "\n", capture_output=True, text=True, timeout=60)
        assert done.returncode == 0 and not done.stderr, done.stdout[-200:] + done.stderr
        return [numbers(line) if line[0] in "-0123456789" else line for line in done.stdout.splitlines()]
    return run


def text(screen):
    """What a screen says: the way it is up, and its lines."""
    way, height = screen[0].split()
    listed = re.findall(r"\{(0x[^}]*)\}", (modules.CODE / "core/font.h").read_text())
    font = {tuple(int(column, 16) for column in glyph.split(", ")): chr(32 + i) for i, glyph in enumerate(listed)}

    def line(top, size):
        columns = [sum((screen[1 + top + y * size][x] == "#") << y for y in range(8)) for x in range(0, 128, size)]
        return "".join(font.get(tuple(columns[x:x + 5]), "\N{REPLACEMENT CHARACTER}") for x in range(0, len(columns) - 5, 6)).rstrip()
    middle = int(height) // 2 - 8
    return way, [line(0, 1), line(middle, 2), line(int(height) - 8, 1)]


@pytest.mark.parametrize("side", ["lhs", "rhs"])
@pytest.mark.parametrize("module", [BALL, PAD, KNOB, SCREEN, FOUR, NONE])
def test_one_firmware_tells_the_modules_apart(any_module, side, module):
    """Each does what it is for, and nothing that another one would."""
    moves = {BALL: "move 40 20", PAD: "pad 0 0 1 40 20"}.get(module, "run 1")
    said = any_module("run 1500", moves, "run 30", "pointer", f"turn {CLICK}", "run 20", "turned",
                      press("MOSI"), "run 20", "keys", press("MOSI", "release"), "run 400", "screen", side=side, module=module)
    pointer, (turned,), (keys,), screen = *said[:3], said[3:]
    assert any(pointer) == (module in (BALL, PAD))
    assert turned == (module in (KNOB, SCREEN))
    assert bool(keys) == (module == FOUR)
    assert (screen != ["dark"]) == (module == SCREEN) and (screen == ["dark"] or text(screen)[0] == side)


@pytest.mark.parametrize("module", [KNOB, SCREEN, FOUR, SWITCHES])
def test_a_module_that_the_firmware_doesnt_know_starts_nothing(tmp_path, module):
    """Its lines may be anything, also what the ball's sensor would be asked on."""
    says, gone = re.subn(rf"    \{{.*// {module}\n", "", settings("wired"))
    assert gone == 1
    commands = ("run 5000", "fed", "rest", f"turn {CLICK}", press("GPIO1"), "run 50", "turned", "keys", "screen")
    assert bench(tmp_path, says, module)(*commands) == [[0], [0xFFFF], [0], [0], "dark"]


@pytest.mark.parametrize("there, instead, found", [
    ("for (line_t line = 0; line < LINES; line++) port_input(line);\n    cs", "cs", "two pulls on one line"),
])
def test_looking_for_resistors_disturbs_no_sensor(tmp_path, there, instead, found):
    """A controller can start with pull-ups on its pins, and the ball's board joins two of them."""
    def change(name, text):
        assert name != "bay.c" or there in text
        return text.replace(there, instead) if name == "bay.c" else text
    said = bench(tmp_path, settings("wired"), BALL, change)(READY, "move 3 4", "run 20", "pointer")
    assert found in said[-1]


@pytest.mark.parametrize("side", ["lhs", "rhs"])
def test_the_four_keys_come_in_reading_order_on_both_halves(any_module, side):
    order = IN_READING_ORDER if side == "lhs" else IN_READING_ORDER[::-1]
    said = any_module(*(line for key in order for line in (press(key), "run 10", "keys", press(key, "release"), "run 10")), "keys",
                      side=side, module=FOUR)
    assert said == [[1], [2], [4], [8], [0]]


# ---- the switches, the sliders, the dial, the larger screen, and a controller of the module's own

@pytest.mark.parametrize("side", ["lhs", "rhs"])
@pytest.mark.parametrize("module", [SWITCHES, LARGE, "screen-13-ssd1306", SLIDERS, DIAL, TOUCH])
def test_one_firmware_tells_these_apart_too(any_module, side, module):
    does = {SLIDERS: "slide 0 800", DIAL: "dial 512", TOUCH: "own_move 3 4"}.get(module, "run 1")
    said = any_module("run 1500", does, "run 200", "pointer", "slid", "turned", press("MOSI"), "run 20", "keys", press("MOSI", "release"),
                      "run 400", "screen", side=side, module=module)
    pointer, slid, (turned,), (keys,), screen = *said[:4], said[4:]
    assert (bool(any(pointer[:2])), bool(any(pointer[2:4]))) == (module == TOUCH, module == DIAL)
    assert any(slid) == (module == SLIDERS) and not turned
    assert bool(keys & 0xF0F0) == (module == SWITCHES)
    assert (screen != ["dark"]) == (module in (LARGE, "screen-13-ssd1306")) and (screen == ["dark"] or text(screen)[0] == side)


def bits(any_module, *commands, side):
    return [line[0] for line in any_module(*commands, side=side, module=SWITCHES)]


def test_a_switch_is_on_while_it_points_away_from_the_user(any_module):
    """In the right half the module lies turned round, so what is away from the user there is the other contact."""
    first = common.keys_on_modules(resolve(load_keyboards()["tuple58"], "wired", load_plugins())).index(SWITCHES)
    away = {"lhs": "press", "rhs": "release"}
    near = {"lhs": "release", "rhs": "press"}
    for side in ("lhs", "rhs"):
        order = IN_READING_ORDER if side == "lhs" else IN_READING_ORDER[::-1]
        all_near = [press(line, near[side]) for line in order]
        said = bits(any_module, *all_near, "run 50", "keys", *(line for one in order for line in (
            press(one, away[side]), "run 10", "keys", press(one, near[side]), "run 10")), "run 60000", "keys", side=side)
        assert [one >> first for one in said] == [0, 1, 2, 4, 8, 0], side
        held = bits(any_module, *(press(line, away[side]) for line in order), "run 60000", "keys", side=side)
        assert held[0] >> first == 15


def slid(run, *commands, side="lhs"):
    return run("slide 0 500", "slide 1 500", "slide 2 500", "slide 3 500", "run 1500", "slid", *commands, side=side, module=SLIDERS)


def step(per_mille):
    """Of 20 from end to end. The last one is a little before the end: 3.3 V are 26400 of the ADC's counts, and 25200 are enough."""
    return min(round(per_mille * 26.4 / 1260), 20)


def test_a_slider_says_nothing_until_it_is_moved(any_module):
    assert slid(any_module, "run 60000", "slid") == [[0] * 4] * 2


@pytest.mark.parametrize("side, way", [("lhs", 1), ("rhs", -1)])
def test_the_sliders_are_counted_from_the_left_and_away_from_the_user(any_module, side, way):
    for which in range(4):
        said = slid(any_module, f"slide {which} {500 + 250 * way}", "run 500", "slid", side=side)[-1]
        steps = way * (step(500 + 250 * way) - step(500))
        assert steps > 0 and said == [steps * (at == (which if side == "lhs" else 3 - which)) for at in range(4)]


def test_a_slider_at_its_end_goes_all_the_way(any_module):
    """However far apart the slider and the volume had been before: 50 steps more to either end, as many as Windows has."""
    assert slid(any_module, "slide 2 1000", "run 3000", "slid")[1] == [0, 0, 20 - step(500) + 50, 0]
    assert slid(any_module, "slide 2 0", "run 3000", "slid")[1] == [0, 0, -step(500) - 50, 0]


@pytest.mark.parametrize("held", [20, 200, 600])
def test_a_slider_that_leaves_its_end_early_is_where_it_says(any_module, held):
    """What it would have sent more there stays unsent, or the volume would end up at the end."""
    volume, said = 0, slid(any_module, "slide 2 0", "run 3000", "slid", "slide 2 1000", f"run {held}", "slid",
                           "slide 2 600", "run 3000", "slid")
    for steps in said[1:]:
        volume = max(0, min(20, volume + steps[2]))
    assert volume == step(600)


def test_a_slider_between_two_steps_doesnt_tremble(any_module):
    assert step(541) < step(557)
    shaking = [line for i in range(100) for line in (f"slide 1 {549 + (-1) ** i * 8}", "run 30", "slid")]
    told = [one[1] for one in slid(any_module, *shaking)[1:]]
    assert sum(map(abs, told)) == step(557) - step(500)         # on its way there, and then no more


def test_sliders_whose_cable_was_loose_go_on_from_where_they_are(any_module):
    said = slid(any_module, "unplug", "run 3000", "plug", "slide 3 600", "run 3000", "slid")
    assert said[-1] == [0, 0, 0, step(600) - step(500)]


def test_a_loose_contact_doesnt_move_a_slider(any_module):
    """What the ADC says after that is of the slider before."""
    apart = ("slide 0 100", "slide 1 900", "slide 2 300", "slide 3 700")
    loose = [line for after in range(1, 25) for line in ("unplug", "run 3", "plug", f"run {1000 + after}", "slid", "run 5", "slid")]
    assert not any(any(one) for one in any_module(*apart, "run 1500", *loose, module=SLIDERS))


def test_the_sliders_are_looked_at_less_often_on_a_battery_while_nobody_moves_them(tmp_path):
    run = bench(tmp_path, settings("wireless"), SLIDERS)
    still, moved = (max(rest for (rest,) in run("run 5000", *move, *["rest", "run 1"] * 100)) for move in ((), ("slide 1 900", "run 200")))
    assert moved <= 3 < 20 < still


def test_the_dial_scrolls_as_it_is_turned(any_module):
    """Clockwise is down, on both halves: turned round it still turns the same way."""
    there, back = ["dial 32", "run 10"] * 32, ["dial -32", "run 10"] * 64
    for side in ("lhs", "rhs"):
        said = any_module("run 1500", *there, "pointer", *back, "pointer", side=side, module=DIAL)
        assert [(one[0], one[1], one[2]) for one in said] == [(0, 0, 0)] * 2
        assert said[0][3] < 0 and said[1][3] == -said[0][3]


def test_a_dial_that_lost_its_power_is_set_up_again(any_module):
    set_up, lost, again = any_module("run 1500", "get 0x08", "power", "get 0x08", "run 5000", "get 0x08", module=DIAL)
    assert set_up == again != lost


def test_the_dial_rests_on_a_battery(tmp_path):
    (conf_high,), (conf_low,) = bench(tmp_path, settings("wireless"), DIAL)("run 1500", "get 0x07", "get 0x08")
    assert conf_high & 0x20 and conf_low & 3                    # looks less often once it is still, and never all the time


@pytest.mark.parametrize("module", [LARGE, "screen-13-ssd1306"])
def test_the_larger_screen_says_the_same(any_module, module):
    said = any_module("run 1500", "show 2 1", "run 400", "screen", "power", "show 1 0", "run 400", "screen", "light 0", "run 20", "screen",
                      module=module)
    one = 1 + 64
    assert [text(said[i * one:(i + 1) * one])[1] for i in range(2)] == [["Tuple58", "system", "CAPS LOCK"], ["Tuple58", "fn", ""]]
    assert said[2 * one:] == ["dark"]


def test_a_modules_own_controller_is_heard_and_told(any_module):
    said = any_module("run 1500", "own_told", "own_move 3 -4", "own_scroll 0 8", "own_turn 2", "own_button 1 1", "own_key 5 1", "run 20",
                      "pointer", "turned", "keys", "own_button 1 0", "own_key 5 0", "run 20", "pointer", "keys", "show 2 1", "light 0",
                      "run 20", "own_told", module=TOUCH)
    first = common.keys_on_modules(resolve(load_keyboards()["tuple58"], "wired", load_plugins())).index(TOUCH)
    assert said[0] == [0, 0, 1, 1]
    assert said[1][:2] == [3, -4] and said[1][3] and said[1][4] == 2
    assert said[2:4] == [[2], [1 << first + 5]]
    assert said[4] == [*said[1][:4], 0] and said[5] == [0]
    assert said[6] == [2, 1, 0, 1]


def test_a_modules_controller_that_starts_again_counts_from_the_start(any_module):
    said = any_module("run 1500", "own_move 100 50", "own_turn 3", "run 20", "pointer", "turned", "power", "run 200", "pointer", "turned",
                      "own_told", "own_move 1 2", "own_turn 1", "run 20", "pointer", "turned", "own_turn 1", "run 20", "turned", side="rhs",
                      module=TOUCH)
    before, turned, again, still, told, after, *clicks = said
    assert (before[:2], turned) == ([100, 50], [3])
    assert (again, still, told) == (before, [0], [0, 0, 1, 1])
    assert (after[:2], clicks) == ([101, 52], [[1], [1]])


def test_a_count_that_is_read_halfway_isnt_believed(any_module):
    said = any_module("run 1500", "own_move 255 0", "run 20", "pointer", "own_half 0", "run 20", "pointer", "own_half 1", "run 20",
                      "pointer", module=TOUCH)
    assert [at[0] for at in said] == [255, 255, 256]


def test_keys_of_a_modules_controller_that_no_longer_answers_are_let_go_of(any_module):
    pressed = ("run 1500", "own_key 2 1", "own_button 0 1", "run 20", "keys", "pointer")
    keys, before, gone, after = any_module(*pressed, "unplug", "run 6000", "keys", "pointer", module=TOUCH)
    assert keys[0] and before[4] and not gone[0] and not after[4]


def test_what_a_modules_controller_said_while_nobody_heard_isnt_lost(any_module):
    """Its movement, its knob's clicks, and a button that went down meanwhile. The keys are let go of while it doesn't answer."""
    for loose in (3, 20, 300):
        said = any_module("run 1500", "own_key 2 1", "run 20", "unplug", "own_move 5 5", "own_turn 2", "own_button 0 1", f"run {loose}",
                          "plug",
                          "run 3000", "pointer", "turned", "keys", module=TOUCH)
        first = common.keys_on_modules(resolve(load_keyboards()["tuple58"], "wired", load_plugins())).index(TOUCH)
        assert (said[0][:2], said[0][4], said[1:]) == ([5, 5], 1, [[2], [1 << first + 2]]), loose


def test_a_read_that_fails_loses_nothing_of_what_a_modules_controller_said(any_module):
    """Once or a few times, on its way or while the half starts it again."""
    for times in range(1, 6):
        said = any_module("run 1500", "own_key 2 1", "own_button 1 1", "run 20", f"fail {times}", "own_move 5 5", "own_turn 2",
                          "own_button 0 1",
                          "run 9000", "pointer", "turned", "keys", "own_move 1 0", "run 20", "pointer", module=TOUCH)
        assert (said[0][:2], said[0][4], said[1:3]) == ([5, 5], 3, [[2], [1 << first_key(TOUCH) + 2]]), times
        assert said[3][:2] == [6, 5], times


def test_a_modules_controller_that_starts_late_is_found(any_module):
    for after in (300, 1500, 30000):
        said = any_module("unplug", f"run {after}", "plug", "run 61000", "own_move 3 4", "run 20", "pointer", module=TOUCH)
        assert said[0][:2] == [3, 4], after


def test_an_unknown_module_that_would_be_asked_starts_nothing(any_module):
    said = any_module("run 5000", "fed", press("GPIO1"), "run 50", "turned", "keys", "slid", "pointer", "screen", module="unknown")
    assert said == [[0], [0], [0], [0] * 4, [0] * 5, "dark"]


def test_a_key_that_bounces_is_one_key(any_module):
    down, up = press("SCLK"), press("SCLK", "release")
    assert any_module(down, "run 2", up, "run 1", "keys", down, "run 3", up, "run 2", "keys", down, "run 10", "keys", up, "run 2", down,
                      "run 10", "keys", side="lhs", module=FOUR) == [[0], [0], [2], [2]]


@pytest.mark.parametrize("module", [KNOB, SCREEN])
def test_each_click_of_the_knob_counts_once(any_module, module):
    bounce = ["turn 1", "run 1", "turn -1", "run 1"] * 5
    said = any_module(f"turn {5 * CLICK}", "run 50", "turned", "turned", f"turn {-3 * CLICK}", "run 50", "turned", *bounce,
                      f"turn {CLICK}", "run 50", "turned", module=module)
    assert said == [[5], [0], [-3], [1]]


def test_the_screen_says_the_layer_and_caps_lock(any_module):
    said = any_module("run 400", "screen", "show 2 1", "run 400", "screen", "show 0 0", "run 400", "screen", module=SCREEN)
    one = 1 + 32
    assert [text(said[i * one:(i + 1) * one])[1] for i in range(3)] == [
        ["Tuple58", "base", ""], ["Tuple58", "system", "CAPS LOCK"], ["Tuple58", "base", ""]]


@pytest.mark.parametrize("between", [100, 400, 5000])
def test_a_knob_that_is_turned_slowly_counts_every_click(any_module, between):
    said = any_module("turn 1", "run 10", "turn -1", "run 10", *["turn 1", f"run {between}"] * 10, "turned", module=KNOB)
    assert said == [[10 // CLICK]]


def test_a_knob_whose_resistor_has_a_bad_joint_is_no_short(any_module):
    """It is taken for a module with a sensor, and at this click both its contacts are closed."""
    assert any_module(f"turn {CLICK}", "run 70000", "turned", module="knob-bad-joint") == [[0]]


def test_the_screen_goes_on_after_weeks(any_module):
    """The clock in ms goes round after 50 days, and has a sign after 25."""
    for days in (24, 25, 40, 49, 50, 75):
        said = any_module("run 400", f"days {days}", "show 1 0", "run 400", "screen", "light 0", "run 20", "screen", "rest", module=SCREEN)
        assert text(said[:33])[1][1] == "fn" and said[33:] == ["dark", [0xFFFF]], days
    for days in (24, 25, 40, 49, 50, 75):
        assert any_module("run 1000", f"days {days}", "move 40 20", "run 20", "pointer", module=BALL)[0][:2] == [40, 20]


def test_a_screen_that_lost_its_supply_for_a_moment_comes_back(any_module):
    """It answers again before anything has asked, but is off and has forgotten how it is joined to its dots."""
    for again in (("show 1 0",), ("show 1 0", "show 0 0"), ("light 0", "run 20", "light 1")):
        said = any_module("run 400", "power", *again, "run 400", "screen", module=SCREEN)
        assert text(said)[1][1] == ("fn" if again == ("show 1 0",) else "base")


def test_a_screen_that_never_answers_is_left_alone(any_module):
    """After a while, and until somebody types again."""
    assert any_module("mute 1", "run 5000", "rest", "run 20000", "rest", module=SCREEN)[1] == [0xFFFF]
    said = any_module("mute 1", "run 20000", "mute 0", "light 0", "run 10", "light 1", "run 400", "screen", module=SCREEN)
    assert text(said)[1][1] == "base"


@pytest.fixture(scope="module")
def lights(tmp_path_factory):
    """The LEDs' code of one half under QMK. The other half is what a test says it is."""
    program = tmp_path_factory.mktemp("lights") / "lights"
    subprocess.run([*STRICT, f"-DDIMMED_BRIGHTNESS={LIGHTING.DIMMED}", f"-DRGB_MATRIX_MAXIMUM_BRIGHTNESS={LIGHTING.BRIGHTNESS_CAP}",
                    f"-I{Path(LIGHTING.__file__).parents[1]}", f"-I{BENCH / 'qmk'}",
                    f"-I{modules.CODE.parent}", "-o", program, BENCH / "qmk/lights.c"], check=True)

    def run(*commands):
        said = subprocess.run([program], input="\n".join(commands) + "\n", capture_output=True, text=True, check=True, timeout=60)
        return numbers(said.stdout)
    return run


FULL, LESS = LIGHTING.BRIGHTNESS_CAP, LIGHTING.DIMMED


@pytest.mark.parametrize("master", [1, 0])
@pytest.mark.parametrize("ours, theirs", [(0, 0), (0, 1), (1, 0), (1, 1)])
def test_a_module_that_draws_a_lot_dims_both_halves(lights, master, ours, theirs):
    """And until the halves have spoken there may be one."""
    said = lights(f"master {master}", f"dims {ours}", f"other {theirs}", "lit", "run 600", "lit")
    assert said == [LESS, LESS if ours or theirs else FULL]


def test_the_light_goes_down_when_the_other_half_is_gone(lights):
    """It may come back with another module in it."""
    assert lights("master 1", "run 600", "lit", "linked 0", "run 600", "lit", "linked 1", "run 600", "lit") == [FULL, LESS, FULL]


def test_an_answer_that_gets_lost_changes_nothing(lights):
    assert lights("master 1", "run 600", "lit", "deaf 1", "run 600", "lit") == [FULL, FULL]
    assert lights("master 1", "deaf 1", "run 600", "lit", "deaf 0", "run 600", "lit") == [LESS, FULL]


def test_a_half_that_answers_before_it_has_started_says_nothing(lights):
    assert lights("master 1", "silent 1", "run 600", "lit", "silent 0", "run 600", "lit") == [LESS, FULL]


def test_a_brightness_from_an_earlier_firmware_is_cut(lights):
    assert lights("stored 255", "master 1", "run 600", "lit") == [FULL]


@pytest.mark.parametrize("module", [NONE, BALL, PAD, KNOB, SCREEN, FOUR, SWITCHES, LARGE, SLIDERS, DIAL, TOUCH])
def test_a_half_knows_whether_its_module_draws_a_lot(any_module, module):
    assert any_module("run 1500", "dims", module=module) == [[int(module in (SCREEN, LARGE, TOUCH))]]


@pytest.mark.parametrize("module", [LARGE, TOUCH])
def test_a_module_that_answers_late_dims_the_leds_until_then_too(any_module, module):
    assert any_module("mute 1", "power", "dims", "run 5000", "dims", "mute 0", "run 61000", "dims", module=module) == [[1], [1], [1]]
    assert any_module("run 1500", "dims", module="unknown") == [[1]]


def test_the_screen_goes_dark_and_comes_back(any_module):
    """Also after its supply has failed for a moment, once there is something new to say."""
    assert any_module("run 400", "light 0", "run 20", "screen", "rest", module=SCREEN) == ["dark", [0xFFFF]]
    assert text(any_module("run 400", "light 0", "run 20", "show 1 0", "light 1", "run 400", "screen", module=SCREEN))[1][1] == "fn"
    assert any_module("run 400", "sleep", "screen", "fed", module=SCREEN)[0] == "dark"
    assert text(any_module("run 400", "unplug", "show 1 0", "run 400", "plug", "power", "run 1500", "screen", module=SCREEN))[1][1] == "fn"


def test_qmk_reads_every_key_of_a_half(qmk_half):
    for side in ("lhs", "rhs"):
        said = qmk_half(*(line for row in range(5) for column in range(6)
                          for line in (f"key {row} {column}", "run 2", "matrix", f"key {row} {column}")), side=side)
        assert said == [[(1 << column) * (row == at) for at in range(5)] for row in range(5) for column in range(6)]
    assert qmk_half("key 0 0", "key 0 5", "key 3 0", "run 2", "matrix") == [[33, 0, 0, 1, 0]]       # no fourth one appears


def test_a_modules_keys_are_the_last_column_for_qmk(qmk_half):
    said = qmk_half("key 1 2", *(line for key in IN_READING_ORDER for line in (press(key), "run 10")), "matrix", module=FOUR)
    assert said == [[64, 64 + 4, 64, 64, 0]]


def test_a_modules_key_can_wake_the_computer(qmk_half):
    """While it sleeps QMK only looks at the keys. One that stayed down in there would wake it again and again."""
    down, up = press(IN_READING_ORDER[0]), press(IN_READING_ORDER[0], "release")
    for before, during, wanted in ((), (down,), 64), ((down, "run 10"), (up,), 0):
        assert qmk_half(*before, *during, "suspend 60", "matrix", module=FOUR) == [[wanted, 0, 0, 0, 0]]


def on_qmk(module, keys):
    """The rows of a half's matrix with these keys of a module down."""
    rows = [0] * 5
    for key in keys:
        rows[(first_key(module) + key) % 5] |= 1 << 6 + (first_key(module) + key) // 5
    return rows


@pytest.mark.parametrize("side", ["lhs", "rhs"])
def test_every_modules_keys_have_their_place_in_qmks_matrix(qmk_half, side):
    away = "press" if side == "lhs" else "release"
    for at, line in enumerate(IN_READING_ORDER if side == "lhs" else IN_READING_ORDER[::-1]):
        others = [press(one, {"press": "release", "release": "press"}[away]) for one in IN_READING_ORDER if one != line]
        assert qmk_half("run 20", *others, press(line, away), "run 20", "matrix", side=side, module=SWITCHES) == [on_qmk(SWITCHES, [at])]
    for key in range(8):
        assert qmk_half("run 1500", f"own_key {key} 1", "run 20", "matrix", side=side, module=TOUCH) == [on_qmk(TOUCH, [key])]


def test_a_switch_that_is_on_lets_the_computer_sleep(qmk_half):
    """QMK takes any key that is down then for one that shall wake it. Once it is awake the switch is on again. Other keys do wake it."""
    on = press(IN_READING_ORDER[1])
    assert qmk_half(on, "run 20", "suspend 200", "matrix", "run 2", "matrix", module=SWITCHES) == [[0] * 5, on_qmk(SWITCHES, [1])]
    assert qmk_half(on, "run 20", "suspend 200", "key 2 3", "suspend 60", "matrix", module=SWITCHES) == [[0, 0, 8, 0, 0]]


def test_a_switch_keeps_its_layer_on_under_qmk(qmk_half):
    """Another key for the same layer is let go of. In this keymap each of a module's keys is the layer after its row."""
    for key, line in enumerate(IN_READING_ORDER):
        layer = 1 << 1 + (first_key(SWITCHES) + key) % 5
        assert qmk_half(press(line), "run 20", "off 1", press(line, "release"), "run 20", "off 1", module=SWITCHES) == [[1 | layer], [1]]


MIDDLE = tuple(f"slide {which} 500" for which in range(4))


def test_the_sliders_are_heard_under_qmk(qmk_half):
    said = qmk_half(*MIDDLE, "run 1000", "slide 1 700", "run 1000", "which", module=SLIDERS)
    assert said == [[step(700) - step(500), *[2, 1] * (step(700) - step(500))]]


def test_the_half_without_the_computer_adds_nothing_to_a_queue_that_is_being_read(qmk_half):
    said = qmk_half("master 0", *MIDDLE, "run 1000", "slide 0 700", "slide 3 300", "run 300", "clicks",
                    *["run 1", "clicks"] * 40, module=SLIDERS)
    assert said[0][0] <= 4 and sum(count for count, *_ in said) == step(700) - step(500) + step(500) - step(300)


def test_the_screen_goes_dark_while_the_computer_sleeps(qmk_half):
    assert qmk_half("run 500", "quiet 60000", "suspend 1000", "screen", module=SCREEN) == ["dark"]


def test_no_click_gets_lost_when_qmks_queue_is_full(qmk_half):
    assert qmk_half("room 2", f"turn {5 * CLICK}", "run 50", "clicks", "run 1", "clicks", "run 1", "clicks", "run 1", "clicks",
                    module=KNOB) == [[2, 1, 1], [2, 1, 1], [1, 1], [0]]
    assert qmk_half(f"turn {-2 * CLICK}", "run 50", "clicks", side="rhs", module=SCREEN) == [[2, 0, 0]]


def test_the_screen_under_qmk(qmk_half):
    assert text(qmk_half("layer 1", "caps 1", "run 500", "screen", side="rhs", module=SCREEN)) == ("rhs", ["Tuple58", "fn", "CAPS LOCK"])
    assert qmk_half("run 500", "quiet 60000", "run 20", "screen", module=SCREEN) == ["dark"]


# ---- QMK's I2C, and what the half with USB makes of it all

@pytest.mark.parametrize("held_for, scl_held, wanted", [
    (0, 0, [1, 1, 0]),                          # nothing is wrong
    (4, 0, [1, 1, 4]),                          # a chip that was interrupted in a byte
    (99, 0, [0, 0, 9]), (0, 1, [0, 0, 0]),      # a short: the driver, which would wait for it, isn't even asked
])
def test_a_bus_that_is_held_low(tmp_path, held_for, scl_held, wanted):
    program = tmp_path / "bus"
    subprocess.run([*STRICT, f"-I{BENCH / 'qmk'}", f"-I{modules.CODE}", "-o", program, modules.CODE / "qmk/port.c", BENCH / "qmk/bus.c"],
                   check=True, timeout=60)
    done = subprocess.run([program, str(held_for), str(scl_held)], capture_output=True, text=True, check=True, timeout=10)
    *said, us, scl_is_the_drivers = numbers(done.stdout)
    assert said == wanted and us <= 100 and scl_is_the_drivers


def under_qmk(folder, says, lhs, rhs, change=lambda name, text: text):
    program = compiled(folder, "halves", says, ("qmk/pointing.c", "qmk/port.c", "qmk/halves.c", "qmk/i2c.c", *MODULE), change)

    def run(*commands, usb="lhs"):
        done = subprocess.run([program, usb, *((lhs, rhs) if usb == "lhs" else (rhs, lhs))], input="\n".join(commands),
                              capture_output=True, text=True, timeout=60)
        assert done.returncode == 0 and not done.stderr, done.stdout[-200:] + done.stderr
        return [numbers(line) for line in done.stdout.splitlines()]
    return run


@pytest.fixture(scope="module")
def halves(tmp_path_factory):
    return under_qmk(tmp_path_factory.mktemp("halves"), settings("wired"), BALL, BALL)


@pytest.fixture(scope="module")
def with_pad(tmp_path_factory):
    return under_qmk(tmp_path_factory.mktemp("with-pad"), settings("wired"), NONE, PAD)


BEGUN = ("look 2 2", "send")                    # the first report only says where it is
STARTED = ("run 1000", "move 2 2", "run 30")    # the same for the half with USB, once its sensor runs
MOVED = (*BEGUN, "look 2 0", "send", "look -2 0", "send")


def total(reports):
    return [sum(report[i] for report in reports) for i in range(4)]


def test_nothing_gets_lost_between_the_halves(halves):
    """The halves look at their own pace, and the ball goes far enough for the counts to go round their 16 bits."""
    dice, commands, moved = random.Random(1), [], [0, 0]
    for _ in range(8000):
        what = dice.random()
        if what < 0.4:
            x, y = dice.randint(-100, 200), dice.randint(-200, 100)
            moved = [moved[0] + x, moved[1] + y]
            commands.append(f"look {x} {y}")
        else:
            commands.append("look 0 0" if what < 0.6 else "send")
    reports = halves(*BEGUN, *commands, "send")[1:]
    assert abs(moved[0]) > 2 ** 16 and abs(moved[1]) > 2 ** 16
    assert total(reports) == [math.trunc(way * SPEED) for way in moved] + [0, 0]


@pytest.mark.parametrize("meanwhile", [("look 0 0", "send"), ()], ids=["still", "moving"])
def test_a_half_that_restarts_doesnt_throw_the_pointer(halves, meanwhile):
    """Also when the ball moves at once, so that the other half never sees it at 0, 0."""
    reports = halves(*["look 2000 900", "send"] * 2, "restart", *meanwhile, "look 8 8", "send", "look 2 4", "send")
    assert reports[-1][:2] == [1, 2] and {tuple(report) for report in reports[2:-1]} == {(0,) * 4}


def test_the_half_with_usb_moves_the_pointer_too(halves, with_pad):
    """Through QMK's own start, its loop and its pins, on either half."""
    for usb in ("lhs", "rhs"):
        *_, went = halves(*STARTED, "move 40 -20", "run 30", usb=usb)
        assert went == ([20, -10, 0, 0, 0] if usb == "rhs" else [-20, 10, 0, 0, 0])
    speed = int(re.search(r"IQS5XX\] = [^}]*\.speed = (\d+)", settings("wired"))[1]) / 100
    *_, went, tapped = with_pad("run 1000", "pad 0 0 1 9 9", "run 30", "pad 0 0 1 -12 6", "run 30", "pad 1 0 0 0 0", "run 100", usb="rhs")
    assert went == [12 * speed, -6 * speed, 0, 0, 0] and tapped[4] == 1


def test_what_moves_while_the_computer_sleeps_doesnt_count(halves):
    """The desk may have been bumped, on either half."""
    said = halves(*STARTED, "move 40 0", "run 30", "move 1000 -750", "suspend 60000", "run 30", "move 2 4", "run 30", usb="rhs")
    assert [went[:2] for went in said[1:]] == [[0, 0], [20, 0], [0, 0], [0, 0], [1, 2]]
    said = halves(*BEGUN, "asleep 1000 -750", "suspend 60000", "run 30", "look 2 4", "send", usb="lhs")
    assert said[1:] == [[0] * 5, [0] * 5, [1, 2, 0, 0]]


def test_what_turns_while_the_computer_sleeps_doesnt_count(tmp_path):
    knob = under_qmk(tmp_path, settings("wired"), KNOB, NONE)
    turns = ["turn 1", "run 2"] * CLICK
    assert knob(*turns, "turned", *turns, "suspend 60", "turned")[-1] == [0] and [1] in knob(*turns, "turned")


def test_what_was_done_while_the_link_was_out_doesnt_come_in_one_go(halves):
    lost = ("link 0", "send", "wheel 0 100", "look 60 60", "link 1", "send", "wheel 0 4", "look 2 4", "send")
    assert halves(*BEGUN, *lost)[2:] == [[0] * 4, [1, 2, 0, 1]]


@pytest.mark.parametrize("usb", ["lhs", "rhs"])
def test_a_button_ends_when_the_link_is_lost(halves, usb):
    assert halves("hold 1", "buttons", "link 0", "buttons", usb=usb) == [[1], [0]]


def test_a_long_silence_doesnt_scroll_the_wrong_way(halves):
    """The link can fail while the ball rolls on. What piles up is dropped, and not sent as a jump."""
    reports = halves(*BEGUN, f"layers {FN}", *["look 0 2000"] * 5, "send", f"look 0 {STEP}", "send")
    assert reports[1:] == [[0] * 4, [0, 0, 0, -1]]


def test_the_ball_scrolls_while_fn_is_held(halves):
    """Towards you is down, and what is less than a step waits for the rest of it."""
    reports = halves(*BEGUN, f"layers {FN}", *[f"look {STEP // 4} {STEP // 4}", "send"] * 9, "layers 1", "look 12 0", "send")
    assert total(reports[:-1]) == [0, 0, 2, -2] and reports[-1] == [6, 0, 0, 0]


def test_the_ball_scrolls_straight_when_it_rolls_nearly_so(halves):
    """10 degrees off, then the other way: across, once it goes there for a few steps."""
    down, across = ([f"look {x} {y}", "send"] * 40 for x, y in ((8, 46), (46, 8)))
    reports = halves(*BEGUN, f"layers {FN}", *down, *across)[1:]
    assert total(reports[:40])[2:] == [0, -14]
    assert total(reports[40:])[2] >= 10 and total(reports[40:])[3] >= -2


def test_it_moves_slowly_while_system_is_held(halves):
    """To aim: a third as fast, and nothing is lost of it."""
    reports = halves(*BEGUN, f"layers {SYSTEM}", *["look 5 0", "send"] * 12)
    assert total(reports) == [10, 0, 0, 0]


@pytest.mark.parametrize("press, let_go", [("button 1", "button 0"), ("hold 1", "hold 0")], ids=["a key", "a tap"])
def test_the_ball_drags_while_a_button_is_held(halves, press, let_go):
    """The middle button, for one, is on the same layer that scrolls."""
    drag = [f"look {STEP} 0"] if press.startswith("button") else []
    reports = halves(*BEGUN, f"layers {FN}", f"look {STEP} 0", "send", *drag, press, "send", let_go, f"look {STEP} 0", "send")
    assert reports[1:] == [[0, 0, 1, 0], [STEP // 2 * len(drag), 0, 0, 0], [0, 0, 1, 0]]


def test_a_button_is_let_go_of_when_the_link_is_lost(with_pad):
    assert with_pad(*BEGUN, "hold 1", "buttons", "link 0", "buttons", "link 1", "buttons")[1:] == [[1], [0], [1]]


@pytest.mark.parametrize("key, moves", [(0x04, 0), (0xE0, 5), (0xD1, 5), (0x4328, 0), (0x44D2, 5)],
                         ids=["a letter", "Ctrl", "a mouse button", "Enter, tapped", "a mouse button, tapped"])
def test_a_pointer_is_left_alone_while_somebody_types(halves, key, moves):
    """A hand on the keys brushes it. Ctrl and the buttons are pressed to go with it."""
    during, after = halves(*BEGUN, "wait 300", f"type {key}", "wait 50", "look 10 0", "send", "wait 200", "look 10 0", "send")[1:]
    assert (during[0], after[0]) == (moves, 5)


def test_a_player_can_turn_the_pause_off(halves):
    moved = ["type 4", "wait 50", "look 10 0", "send"]
    assert [report[0] for report in halves(*MOVED, *tuned("PtrPause"), *moved, *tuned("PtrPause"), *moved)[-2:]] == [5, 0]


def test_a_tap_while_typing_is_no_click(with_pad):
    """Not even once the time is over, if the finger is still there. A tap that had begun goes on."""
    tap = with_pad(*BEGUN, "type 4", "hold 1", "buttons", "wait 300", "buttons", "hold 0", "buttons", "hold 1", "buttons")
    assert tap[1:] == [[0], [0], [0], [1]]
    assert with_pad(*BEGUN, "hold 1", "buttons", "type 4", "buttons", "hold 0", "buttons")[1:] == [[1], [1], [0]]


# ---- a key that is a layer while it is held

ENTER, RIGHT_BUTTON = 0x4000 | 3 << 8 | 0x28, 0x4000 | 4 << 8 | 0xD2         # QMK's LT(3, KC_ENT) and LT(4, MS_BTN2)


def test_the_ball_scrolls_from_the_moment_that_enter_goes_down(halves):
    """QMK only knows after 0.4 s that it is held. If it is let go of before that but the ball has scrolled, it sends no Enter."""
    reports = halves(*BEGUN, f"down {ENTER}", f"look 0 {STEP}", "send", f"up {ENTER}", "look 0 10", "send")
    assert reports[1:] == [[0, 0, 0, -1], [0], [0, 5, 0, 0]]


def test_enter_is_enter_unless_the_ball_has_scrolled(halves):
    """Also right after it did, and when the ball was only touched."""
    scrolled = (f"down {ENTER}", f"look 0 {STEP}", "send", f"up {ENTER}")
    said = halves(*BEGUN, *scrolled, f"down {ENTER}", f"up {ENTER}", f"down {ENTER}", "look 0 5", "send", f"up {ENTER}")
    assert [line for line in said if len(line) == 1] == [[0], [1], [1]]


@pytest.mark.parametrize("left, moves, scrolls, sent", [
    (0, 64, 0, 1), (100, 28, 0, 1), (120, 8, 0, 1), (127, 1, 0, 1),         # what was left of the last scroll doesn't count
    (0, 128, -1, 0), (100, 128, -1, 0),
])
def test_a_touch_doesnt_swallow_enter(halves, left, moves, scrolls, sent):
    before = (f"down {ENTER}", f"look 0 {STEP}", "send", f"look 0 {left}", "send", f"up {ENTER}", "wait 5000")
    *_, wheel, enter = halves(*BEGUN, *before, f"down {ENTER}", f"look 0 {moves}", "send", f"up {ENTER}")
    assert (wheel[3], enter) == (scrolls, [sent])


N, CTRL, MOUSE1, SCROLL = 0x11, 0xE0, 0xD1, 1 << 3
WAITED = ["look 40 100", "wait 100", "send"] * 3


@pytest.mark.parametrize("key", [N, MOUSE1])                                # a button in the layer that scrolls, and one in all of them
def test_a_drag_through_enter_doesnt_scroll_first(halves, key):
    """QMK keeps the button back until it knows that Enter is held. The drag begins with what came meanwhile."""
    begun = (*BEGUN, f"down {ENTER}", f"down {key}", *WAITED, f"layers {SCROLL}")
    dragged = halves(*begun, "wait 20", "send", "button 2", "look 0 10", "send", "look 0 10", "send")[1:]
    assert dragged == [[0] * 4] * 4 + [[120 * SPEED, 310 * SPEED, 0, 0], [0, 5, 0, 0]]
    clicked = halves(*begun, "wait 10", "send", "wait 40", "send", f"look 0 {STEP}", "send")[1:]
    assert clicked == [[0] * 4] * 5 + [[0, 0, 0, -1]], "the button was gone before the pointer saw it"


def test_what_waits_for_a_button_is_dropped_with_enter(halves):
    begun = (*BEGUN, f"down {ENTER}", f"down {N}")
    for moves, sent in ((40, 1), (STEP, 0)):                                # a touch, and more than one
        said = halves(*begun, f"look 0 {moves}", "send", f"up {ENTER}", "wait 300", "look 0 10", "send")[1:]
        assert said == [[0] * 4, [sent], [0, 5, 0, 0]]


@pytest.mark.parametrize("before, after", [((), ()), ((f"layers {SCROLL}",), ("wait 300",))])
def test_the_pointer_waits_for_nothing_but_a_button(halves, before, after):
    """Not for Ctrl, to zoom, and not once Enter is known to be held."""
    key = N if before else CTRL
    said = halves(*BEGUN, f"down {ENTER}", *before, f"down {key}", *[f"look 0 {STEP}", "send"] * 2, *after, f"up {ENTER}")[1:]
    assert said == [[0, 0, 0, -1]] * 2 + [[0]]


def test_a_key_from_before_enter_makes_nothing_wait(halves):
    begun = (*BEGUN, f"down {MOUSE1}")
    assert halves(*begun, "look 0 10", "send")[1:] == [[0, 5, 0, 0]]
    assert halves(*begun, f"down {ENTER}", f"up {MOUSE1}", f"look 0 {STEP}", "send")[-1] == [0, 0, 0, -1]


def test_the_next_drag_waits_for_its_own_button(halves):
    """Also when the pointer isn't asked before the layer is on."""
    drag = (f"down {ENTER}", f"down {N}", "look 0 100", f"layers {SCROLL}", "send", "wait 20", "button 2", "send")
    said = halves(*BEGUN, *drag, "wait 100", "send", "button 0", f"up {ENTER}", "layers 1", "wait 500", *drag)
    assert [line for line in said[1:] if len(line) == 4] == [[0] * 4, [0, 50, 0, 0], [0] * 4, [0] * 4, [0, 50, 0, 0]]


def test_the_wait_is_over_when_both_keys_are_decided(halves):
    aim = 1 << 4
    said = halves(*BEGUN, f"down {ENTER}", f"down {RIGHT_BUTTON}", f"down {N}", *WAITED, f"layers {aim}", *WAITED, f"layers {aim | SCROLL}",
                  "button 2", "send")
    assert said[1:-1] == [[0] * 4] * 6 and said[-1][1] == pytest.approx(600 * SPEED / 3, abs=1)


@pytest.mark.parametrize("change", ["down", "up"])
def test_the_key_to_aim_doesnt_end_the_wait_for_enters_button(halves, change):
    aims = (f"down {RIGHT_BUTTON}",) if change == "up" else ()
    said = halves(*BEGUN, f"down {ENTER}", *aims, f"down {N}", *WAITED, f"{change} {RIGHT_BUTTON}", "look 0 200", "send",
                  f"layers {SCROLL}", "button 2", "send")
    *before, dragged = [line for line in said[1:] if len(line) == 4]
    assert before == [[0] * 4] * 4 and dragged[1] == pytest.approx(500 * SPEED / (3 if change == "down" else 1), abs=1)


def test_a_drag_with_two_pointers_keeps_them_apart(halves):
    """The module on the lhs lies the other way round, and what each one did comes out once."""
    said = halves(*STARTED, *BEGUN, f"down {ENTER}", f"down {N}", "look 30 0", "move 0 -20", "run 30", f"layers {SCROLL}", "button 2",
                  "run 1", "run 5")
    assert said[-3:] == [[0] * 5, [15, 10, 0, 0, 0], [0] * 5]


def test_a_long_wait_ends_with_a_jump_of_bounded_length(halves):
    said = halves(*BEGUN, f"down {ENTER}", f"down {N}", *["look 1000 0", "send"] * 20, f"layers {SCROLL}", "button 2", "send")
    assert said[-1][0] == 8192 * SPEED


def test_scrolling_starts_afresh_after_a_pause(halves):
    """With `fn` as with Enter: neither what was left of a step nor the way that it went counts then."""
    left = (*BEGUN, f"layers {FN}", f"look 0 {6 * STEP + 100}", "send")
    at_once, later, across = (halves(*left, *then, "send")[-1] for then in (
        ("look 0 60",), ("wait 5000", "look 0 60"), ("wait 5000", f"look {3 * STEP} 0")))
    assert (at_once[3], later[3], across[2]) == (-1, 0, 3)


def test_a_touch_doesnt_swallow_enter_when_steps_are_small(halves):
    """At the fastest setting half a millimetre is a step."""
    fastest = (*MOVED, *tuned(*["PtrScrollFaster"] * 6))
    for moves, sent in ((33, 1), (70, 0)):
        assert halves(*fastest, f"down {ENTER}", f"look 0 {moves}", "send", f"up {ENTER}")[-1] == [sent]


def test_the_angle_turns_scrolling_with_two_fingers_too(with_pad):
    """By a sixth of a turn, up becomes mostly sideways."""
    straight, turned = (total(with_pad(*MOVED, *tuned(*["PtrRight"] * steps), *["wheel 0 8", "send"] * 50)) for steps in (0, 12))
    assert straight[2:] == [0, 100] and turned[2:] == pytest.approx([87, 50], abs=1)


def test_the_pointer_is_slow_from_the_moment_that_the_button_goes_down(halves):
    """And a button is a button, however far the pointer went meanwhile."""
    assert halves(*BEGUN, f"down {RIGHT_BUTTON}", "look 60 0", "send", f"up {RIGHT_BUTTON}")[1:] == [[10, 0, 0, 0], [1]]


def test_the_wheel_doesnt_turn_round_at_its_end(with_pad):
    """More in one report than it can hold, the other way round."""
    keys = tuned(*["PtrScrollFaster"] * 6, "PtrScrollFlip")
    assert with_pad(*MOVED, *keys, "wheel 0 -128", "send")[-1] == [0, 0, 0, 127]


# ---- under ZMK

HEADERS = ("drivers/behavior.h", "zephyr/device.h", "zephyr/drivers/gpio.h", "zephyr/drivers/i2c.h", "zephyr/drivers/sensor.h",
           "zephyr/init.h", "zephyr/input/input.h", "zephyr/kernel.h", "zephyr/settings/settings.h", "zmk/activity.h", "zmk/behavior.h",
           "zmk/event_manager.h",
           "zmk/events/activity_state_changed.h", "zmk/events/keycode_state_changed.h", "zmk/events/position_state_changed.h",
           "zmk/events/hid_indicators_changed.h", "zmk/events/layer_state_changed.h", "zmk/hid.h", "zmk/hid_indicators.h", "zmk/keymap.h",
           "zmk/keys.h", "zmk/split/central.h", "zmk/events/split_peripheral_status_changed.h")
AXES = {(2, 0): "x", (2, 1): "y", (2, 6): "h", (2, 8): "v"}
AWAKE = "run 1000"
SENSOR = 9                                      # the event that says what moves the other half's pointer
THEIRS = f"theirs 2 {SENSOR} 2 0"                # it is a trackpad


def under_zmk(folder, says, module, on_rhs=True, central=True, theirs_too=False, change=lambda name, text: text):
    """One half. The other one's events can be given to it."""
    for header in HEADERS:
        (folder / "headers" / header).parent.mkdir(parents=True, exist_ok=True)
        (folder / "headers" / header).write_text('#include "zmk.h"\n')
    code = ("zmk/module.c", "zmk/knob.c", "zmk/show.c", "zmk/port.c", "zmk/tell.c",
            *(("zmk/central.c", "zmk/hold.c", "zmk/stay.c", "zmk/wheel.c") if central else ()))
    program = compiled(folder, "half", says, (*code, "zmk/half.c", *MODULE), change,
                       (folder / "headers", BENCH / "zmk"),
                       [f"-D{name}={int(value)}" for name, value in (
                           ("ON_THE_RHS", on_rhs), ("CENTRAL", central), ("THEIRS_TOO", theirs_too),
                           ("SWITCHES_FROM", 59 + first_key(SWITCHES)))])

    def run(*commands, module=module):
        done = subprocess.run([program, module], input="\n".join(commands) + "\n", capture_output=True, text=True, timeout=60)
        assert done.returncode == 0 and not done.stderr, done.stdout[-200:] + done.stderr
        return [numbers(line) if line[0] in "-0123456789" else line for line in done.stdout.splitlines()]
    return run


def asked(said):
    """Without what the half says by itself for the other one's screen."""
    return [line for line in said if isinstance(line, list)]


def moved(events):
    """How far, by axis, and the buttons in the order that they changed."""
    out, buttons = dict.fromkeys("xyhv", 0), []
    for type_, code, value, _ in (event for event in events if len(event) == 4):
        if type_ == 1:
            buttons.append((code - 0x100, value))
        elif code != SENSOR:
            out[AXES[type_, code]] += value
    return [*out.values(), *([buttons] if buttons else [])]


@pytest.fixture(scope="module")
def ball_half(tmp_path_factory):
    """The one with the trackball, which talks to the computer. The other one has a trackpad."""
    return under_zmk(tmp_path_factory.mktemp("ball-half"), settings("wireless"), BALL, theirs_too=True)


@pytest.fixture(scope="module")
def pad_half(tmp_path_factory):
    return under_zmk(tmp_path_factory.mktemp("pad-half"), settings("wireless"), PAD, on_rhs=False, central=False)


def test_zmk_moves_the_pointer(ball_half):
    said = ball_half(AWAKE, "move 40 -20", "run 50")
    assert moved(said) == [20, -10, 0, 0] and [ends for *_, ends in said] == [0, 1]        # in one report, or slanted lines get stairs


def test_zmk_loses_no_movement(ball_half):
    dice, commands, went = random.Random(2), [], [0, 0]
    for _ in range(2000):
        x, y = dice.randint(-100, 200), dice.randint(-200, 100)
        went = [went[0] + x, went[1] + y]
        commands += [f"move {x} {y}", f"run {dice.randint(0, 30)}"]
    assert moved(ball_half(AWAKE, *commands, "run 100")) == pytest.approx([way * SPEED for way in went] + [0, 0], abs=1)


def test_what_the_other_half_says_gets_to_the_computer(ball_half, pad_half):
    """Its movement, its scrolling and its taps, each as what it is."""
    told = pad_half(AWAKE, "pad 0 0 1 -12 6", "run 20", "pad 1 0 0 0 0", "run 100", "pad 0 2 2 0 -360", "run 20")
    assert moved(told) == [-12, 6, 0, 16, [(0, 1), (0, 0)]]
    events = [f"theirs {' '.join(map(str, event))}" for event in told]
    speed = int(re.search(r"IQS5XX\] = [^}]*\.speed = (\d+)", settings("wireless"))[1]) / 100
    assert moved(ball_half(AWAKE, *(line for event in events for line in (event, "run 20")))) == [
        -12 * speed, 6 * speed, 0, 4, [(0, 1), (0, 0)]]


def test_what_didnt_fit_in_zephyrs_queue_is_told_soon(ball_half, pad_half):
    """The end of a tap most of all: nothing else would tell it, as nothing moves then."""
    tap = ("pad 1 0 0 0 0", "run 30", "full 1", "run 60", "full 0", "run 20")
    assert moved(pad_half(AWAKE, *tap)) == [0, 0, 0, 0, [(0, 1), (0, 0)]]
    assert moved(ball_half(AWAKE, THEIRS, "theirs 1 256 1 1", "run 20", "full 1", "theirs 1 256 0 1", "run 60", "full 0",
                           "run 20"))[-1] == [
        (0, 1), (0, 0)]
    assert moved(ball_half(AWAKE, "full 1", "move 40 0", "run 60", "full 0", "run 20")) == [20, 0, 0, 0]


def test_a_click_gets_through_while_the_radio_is_busy(ball_half):
    """ZMK tries only once to queue a mouse key, and a button whose end is lost stays down. Both halves' modules move meanwhile."""
    both_move = [THEIRS, *(line for _ in range(125) for line in ("move 4 2", "theirs 2 0 3 0", "theirs 2 1 3 1", "run 8"))]
    said = ball_half(AWAKE, "click 1", "busy 1", *both_move * 3, "click 0", "run 100", "busy 0", "run 50")
    x, y, _, _, buttons = moved(said)
    speed = int(re.search(r"IQS5XX\] = [^}]*\.speed = (\d+)", settings("wireless"))[1]) / 100
    assert buttons == [(1, 1), (1, 0)] and [x, y] == pytest.approx([375 * (2 + 3 * speed), 375 * (1 + 3 * speed)], abs=1)


def test_two_taps_are_two_clicks_while_the_radio_is_busy(tmp_path):
    """And each lands where the pointer was. Of the pad on the half with the computer."""
    half, tap = under_zmk(tmp_path, with_(settings("wireless"), speed=100), PAD), ("pad 1 0 0 0 0", "run 70")
    said = half(AWAKE, "busy 1", "click 1", "click 0", "pad 0 0 1 20 0", "run 10", *tap, "pad 0 0 1 200 0", "run 10", *tap,
                "busy 0", "run 50")
    where, clicked = 0, []
    for type_, code, value, _ in said:
        where += value * (type_ == 2)
        clicked += [abs(where)] * ((type_, code, value) == (1, 0x100, 1))
    assert clicked == [20, 220]


def test_nothing_of_half_a_second_gets_lost_between_two_zmk_halves(pad_half):
    said = pad_half(AWAKE, "pad 0 0 1 9 9", "run 10", "pad 1 0 0 0 0", "run 100", "busy 1", *["pad 0 0 1 3 -2", "run 10"] * 40,
                    "pad 1 0 0 0 0", "run 100", "busy 0", "run 50")
    x, y, _, _, buttons = moved(said)
    assert [x, y] == [9 + 120, 9 - 80] and buttons == [(0, 1), (0, 0)] * 2


def test_a_click_of_the_knob_is_one_step_of_the_wheel(ball_half):
    assert moved(ball_half(AWAKE, *["wheel 1"] * 5, "wheel 0")) == [0, 0, 0, 4]
    assert moved(ball_half(AWAKE, "full 1", *["wheel 1"] * 5, "full 0", "wheel 1")) == [0, 0, 0, 6]


def test_a_sensor_that_hangs_is_found_on_battery_too(ball_half):
    """Its line is quiet then, so nothing else would start the code again."""
    for state in ((), ("idle", "run 9000", "awake")):
        (good,), (lost,), (found,) = asked(ball_half(AWAKE, *state, "get 0x11", "power", "get 0x11", "run 6000", "get 0x11"))
        assert lost != good and found == good


def test_nothing_runs_on_a_half_that_nobody_uses(ball_half):
    said = asked(ball_half(AWAKE, "awake", "runs", "run 60000", "runs", "idle", "run 6000", "runs", "run 60000", "runs"))
    (used,), _, (idle,) = said[1:]
    screens = 12                                # while somebody types the other half is told every 5 s what its screen shows
    assert 10 <= used - screens <= 13 and idle == 0


def test_a_missing_module_costs_little(ball_half, pad_half):
    for half in (ball_half, pad_half):
        (tries,) = half(AWAKE, "unplug", "power", "run 6000", "runs", "run 60000", "runs")[-1]
        assert 50 <= tries <= 200


def test_a_trackpad_that_watches_itself_costs_nothing_while_it_rests(pad_half):
    assert pad_half(AWAKE, "awake", "run 100", "runs", "run 60000", "runs")[1] == [0]


def test_a_tap_ends_when_the_other_half_goes_missing(ball_half):
    before, after = (moved(ball_half(AWAKE, THEIRS, "theirs 1 256 1 1", f"run {ms}")) for ms in (900, 1100))
    assert before[-1] == [(0, 1)] and after[-1] == [(0, 1), (0, 0)]


def test_zmk_scrolls_from_the_moment_that_enter_goes_down(ball_half):
    down = ("down", f"move 0 {STEP}", "run 50", "up")
    said = ball_half(AWAKE, *down, "down", "run 50", "up", "down", "run 350", "up", "down", "run 450", "up", "move 0 20", "run 50")
    assert moved(said) == [0, 10, 0, -1] and [line for line in said if len(line) == 1] == [[0], [1], [1], [0]]


def test_zmk_waits_for_the_button_too(ball_half):
    """It says a little later than the layer that there is one. The drag also arrives if the ball has stopped by then."""
    begun = (AWAKE, "down", "inside 0 1", *["move 0 50", "run 100"] * 3, "layers 9")
    assert moved(ball_half(*begun, "move 0 20", "run 25", "button 2", "move 0 10", "run 50")) == [0, 180 * SPEED, 0, 0]
    assert moved(ball_half(*begun, "run 10", "button 2", "run 10")) == [0, 150 * SPEED, 0, 0]
    assert moved(ball_half(*begun, "run 50", "button 2", "run 50")) == [0] * 4
    assert ball_half(*begun, "run 50", "runs", "run 1000", "runs")[-1][0] < 5, "and then it rests"


@pytest.mark.parametrize("keys, waits", [
    (("down", "inside 0 1"), True), (("down", "inside 2 1"), True), (("down", "inside 1 1"), False),    # a button there, always, never
    (("inside 0 1", "down", "inside 0 0"), False), (("down", "layers 9", "inside 0 1"), False),         # before it, and once it is decided
])
def test_zmk_waits_for_nothing_but_a_button(ball_half, keys, waits):
    assert moved(ball_half(AWAKE, *keys, f"move 0 {STEP}", "run 100")) == [0, 0, 0, 0 if waits else -1]
    sent = ball_half(AWAKE, *keys, f"move 0 {STEP}", "run 100", "up")[-1]
    assert sent == [0], "the ball was moved, so it was no tap"


def test_zmk_leaves_the_pointer_alone_while_somebody_types(ball_half):
    brush = ("move 40 0", "run 50")
    typed = [moved(ball_half(AWAKE, "run 1000", f"type {key}", *brush))[0] for key in ("7 4", "7 0xE0", "12 0xE9")]
    assert typed == [0, 20, 20]


def test_zmk_stores_what_was_set(ball_half):
    faster = ["move 40 0", "run 50"] + [f"tune {KEYS['PtrFaster'] - 0x7E00}"] * 3
    kept, too_soon = (moved(ball_half(AWAKE, *faster, f"run {ms}", "again", "move 40 0", "run 50"))[0] for ms in (6000, 3000))
    assert (kept, too_soon) == (20 + 40, 20 + 20)


def test_a_zmk_half_sleeps_and_wakes(ball_half, pad_half):
    """If ZMK can't switch itself off after all, the pointer goes on."""
    fed, asleep, *after = ball_half(AWAKE, "fed", "sleep", "fed", "run 100", "awake", AWAKE, "move 40 0", "run 50")
    assert (fed, asleep, moved(after)) == ([6], [0], [20, 0, 0, 0])
    assert pad_half(AWAKE, "fed", "sleep", "fed") == [[1], [0]]


# ---- what the keys change

def tuned(*names):
    return [f"type {KEYS[name]}" for name in names]


def test_the_keys_have_the_codes_of_what_they_do():
    """keycodes.py and tuning.h list them in the same order."""
    listed = re.search(r"typedef enum \{ (.*), TUNES \} tune_t;", (modules.CODE / "core/tuning.h").read_text())[1].split(", ")
    assert dict(zip(KEYS, listed, strict=True)) == {
        "PtrSlower": "SLOWER", "PtrFaster": "FASTER", "PtrScrollSlower": "SCROLL_SLOWER", "PtrScrollFaster": "SCROLL_FASTER",
        "PtrLeft": "TURN_LEFT", "PtrRight": "TURN_RIGHT", "PtrScrollFlip": "FLIP_SCROLL", "PtrReset": "RESET_TUNING",
        "PtrPause": "IGNORE_TYPING"}


@pytest.mark.parametrize("keys, percent", [(["PtrFaster"] * 3, 200), (["PtrSlower"] * 3, 50), (["PtrFaster"] * 9, 400),
                                           (["PtrSlower"] * 9 + ["PtrFaster"], 32), (["PtrFaster", "PtrReset"], 100)])
def test_the_speed_is_set_by_key(halves, keys, percent):
    *_, report = halves(*MOVED, *tuned(*keys), "look 200 -200", "send")
    assert report == [percent, -percent, 0, 0]


@pytest.mark.parametrize("turns", [-12, -3, *range(1, 13)])
def test_the_angle_is_set_by_key(halves, turns):
    """A step is 5 degrees clockwise, and a slow movement comes out as the fast one does."""
    keys = tuned(*["PtrRight" if turns > 0 else "PtrLeft"] * abs(turns))
    fast, slow = (total(halves(*MOVED, *keys, *[f"look 0 {-2000 // parts}", "send"] * parts)) for parts in (1, 400))
    angle = math.radians(5 * turns)
    assert fast[:2] == pytest.approx([1000 * math.sin(angle), -1000 * math.cos(angle)], abs=2)
    assert slow == fast


def test_scrolling_is_set_by_key(halves, with_pad):
    """Both what the ball turns into scrolling and what comes as such from a trackpad, in quarters of a step."""
    keys = tuned(*["PtrScrollFaster"] * 3, "PtrScrollFlip")
    assert total(halves(*MOVED, *keys, f"layers {FN}", *[f"look 0 {STEP // 2}", "send"] * 8)) == [0, 0, 0, 8]
    assert total(with_pad(*MOVED, "wheel 0 4", "send", *["wheel 0 1", "send"] * 4)) == [0, 0, 0, 2]
    assert total(with_pad(*MOVED, *keys, *["wheel 0 1", "send"] * 4)) == [0, 0, 0, -2]
    assert total(with_pad(*MOVED, *tuned(*["PtrScrollSlower"] * 6), *["wheel 0 -4", "send"] * 8)) == [0, 0, 0, -2]


def test_what_was_set_is_stored(halves):
    keys = tuned("PtrFaster", "PtrFaster", "PtrFaster", "PtrScrollSlower", "PtrScrollFlip", *["PtrLeft"] * 12)
    moves = ("look 0 1000", "send", f"layers {FN}", *[f"look {STEP} 0", "send"] * 9)
    before, after = halves(*MOVED, *keys, *moves), halves(*MOVED, *keys, "again", *moves)
    assert before == after and before != halves(*MOVED, *moves)


def test_a_key_changes_the_module_that_was_moved_last(halves):
    """With one on each half."""
    own = ("move -20 0", "run 30")                  # the module lies the other way round on the lhs
    reports = halves(*STARTED, *BEGUN, *own, *tuned("PtrFaster", "PtrFaster", "PtrFaster"), *own, "look 20 0", "send")
    assert [report[0] for report in reports[3:]] == [10, 20, 10]


def test_both_halves_modules_move_the_pointer(halves):
    assert halves(*STARTED, *BEGUN, "look 10 0", "move 0 -20", "run 30")[-1] == [5, 10, 0, 0, 0]


PAGE = (Path(__file__).parents[1] / "docs/pointing.md").read_text()
ON_THE_PAGE = {                                 # what a row says there: the layer, and what its keys do
    "hold `Enter` and press `N` or `H` | right click, `Y` a middle click": ("scroll", {"N": "Mouse2", "H": "Mouse2", "Y": "Mouse3"}),
    "hold `fn` and press `F`, `D` or `S` | left, right and middle click": ("fn", {"F": "Mouse1", "D": "Mouse2", "S": "Mouse3"}),
    "`I`, `K` | the pointer goes faster, slower": ("system", {"I": "PtrFaster", "K": "PtrSlower"}),
    "`L`, `J` | scrolling goes faster, slower": ("system", {"L": "PtrScrollFaster", "J": "PtrScrollSlower"}),
    "`U`, `O` | turns \"up\" to the left, to the right": ("system", {"U": "PtrLeft", "O": "PtrRight"}),
    "`P` | scrolls the other way round": ("system", {"P": "PtrScrollFlip"}),
    "`;` | the pointer no longer keeps still": ("system", {";": "PtrPause"}),
    "`-` | everything as it was": ("system", {"-": "PtrReset"}),
}


@pytest.mark.parametrize("row", ON_THE_PAGE)
def test_the_keys_do_what_the_page_says(row):
    design = resolve(load_keyboards()["tuple58"], "wired-trackball", load_plugins())
    layers = {layer.name: common.names(design, layer) for layer in design.keyboard.layers}
    layer, keys = ON_THE_PAGE[row]
    assert f"| {row}" in PAGE and {key: layers[layer][layers["base"].index(key)] for key in keys} == keys


def test_the_page_says_how_long_enter_may_be_held():
    assert PAGE.count(f"{common.TAP_MS / 1000} s") == 3


def test_the_inner_thumb_keys_are_the_buttons():
    design = resolve(load_keyboards()["tuple58"], "wired-trackball", load_plugins())
    base = common.names(design, design.keyboard.layers[0])
    assert "left click on the right half's, right click on the left half's" in PAGE
    assert [name.partition("/")[0] for name in base[base.index("Space") + 1:][:3]] == ["Mouse2", "Mouse1", "Enter"]


# ---- modules without a sensor under ZMK

@pytest.fixture(scope="module")
def zmk_halves(tmp_path_factory):
    """Both, for any module."""
    folder = tmp_path_factory.mktemp("zmk-halves")
    return {side: under_zmk(folder / side, settings("wireless"), NONE, on_rhs=side == "rhs", central=side == "rhs")
            for side in ("lhs", "rhs")}


@pytest.mark.parametrize("side", ["lhs", "rhs"])
def test_a_modules_keys_and_knob_reach_zmk(zmk_halves, side):
    """As keys and a knob of the half they are on, and nothing runs in between."""
    line, last = IN_READING_ORDER[0 if side == "lhs" else -1], 59 + 3
    assert zmk_halves[side](AWAKE, press(line), "run 10", press(line, "release"), "run 10", press("GPIO1" if side == "lhs" else "GPIO2"),
                                  "run 10", module=FOUR) == ["key 59 1", "key 59 0", f"key {last} 1"]
    turned = zmk_halves[side](AWAKE, f"turn {CLICK}", "run 10", f"turn {-2 * CLICK}", "run 10", module=KNOB)
    assert turned == ["clicks 1", "clicks -1", "clicks -1"]
    for module in (FOUR, KNOB, NONE):
        *_, (runs,) = zmk_halves[side]("run 20000", "runs", "run 60000", "runs", module=module)
        assert runs == (0 if module != NONE else runs) and runs < 100


def test_zmk_shows_the_layer_on_both_halves(zmk_halves):
    """Only one of them knows it, and tells the other."""
    told = zmk_halves["rhs"](AWAKE, "layers 5", "run 10", "caps 1", "run 500", module=SCREEN)
    assert told == ["other 2", "other 258"]
    here = zmk_halves["rhs"](AWAKE, "layers 5", "caps 1", "run 500", "screen", module=SCREEN)[1:]
    there = zmk_halves["lhs"](AWAKE, "told 2", "told 258", "run 500", "screen", module=SCREEN)
    assert text(here) == ("rhs", ["Tuple58", "system", "CAPS LOCK"]) and text(there) == ("lhs", ["Tuple58", "system", "CAPS LOCK"])


@pytest.mark.parametrize("module", [SCREEN, FOUR, KNOB, SWITCHES, LARGE, SLIDERS, DIAL, TOUCH])
def test_a_half_sleeps_with_any_module(zmk_halves, module):
    """A turn of the knob doesn't wake it, and nothing feeds the module but the pull-ups that its keys wake it with."""
    said = zmk_halves["lhs"](AWAKE, "sleep", "supply 0", f"turn {CLICK}", "run 1000", "fed", "floats", "screen", module=module)
    assert said == [[4 if module == FOUR else 0], [0], "dark"]


def test_a_switch_doesnt_wake_a_half(zmk_halves):
    """On or off, on either half: without a supply its line is low either way."""
    for side in ("lhs", "rhs"):
        for on in ((), (press("SCLK"),)):
            assert asked(zmk_halves[side](*on, AWAKE, "sleep", "supply 0", "run 1000", "fed", module=SWITCHES)) == [[0]]
            assert "woken" not in zmk_halves[side](*on, AWAKE, "sleep", "supply 0", "run 1000", module=SWITCHES)


def test_a_switch_keeps_its_layer_on_under_zmk(zmk_halves):
    """Whatever key for it is let go of, until the switch itself is put off. On the rhs one that is on has its line high."""
    order = IN_READING_ORDER[::-1]
    off = [press(line) for line in order]
    said = asked(zmk_halves["rhs"](*off, AWAKE, press(order[1], "release"), "run 20", "on", "off 1", "run 20", "on", "off 4", "run 20",
                                   "on",
                                   press(order[1]), "run 20", "on", module=SWITCHES))
    assert said == [[3], [3], [3], [1]]


def test_a_switch_is_told_again_after_the_link_was_gone(zmk_halves):
    key = 59 + first_key(SWITCHES) + 1
    said = zmk_halves["lhs"](press("SCLK"), AWAKE, "run 5000", "link 0", "run 9000", "link 1", "run 20000", module=SWITCHES)
    assert said == [f"key {key} 1"] * 3
    assert zmk_halves["lhs"](AWAKE, press(IN_READING_ORDER[0]), "run 20", "link 1", "run 9000", module=FOUR) == [
        f"key {59 + first_key(FOUR)} 1"]


def test_all_four_buttons_of_a_modules_controller_can_be_held(zmk_halves, ball_half):
    """For as long as one likes, on either half. The half without the computer says so again and again, and the other one lets go of a
    button that it no longer hears of."""
    for button in range(4):
        there = zmk_halves["lhs"]("run 1500", f"own_button {button} 1", "run 3000", f"own_button {button} 0", "run 3000", module=TOUCH)
        there = [event for event in there if event[:2] != [2, SENSOR]]
        assert 10 <= len(there) <= 20 and there[-1] == [1, 256 + button, 0, 1] and all(one == [1, 256 + button, 1, 1] for one in there[:-1])
        here = zmk_halves["rhs"]("run 1500", f"own_button {button} 1", "run 3000", f"own_button {button} 0", "run 3000", module=TOUCH)
        assert asked(here) == [[1, 256 + button, 1, 1], [1, 256 + button, 0, 1]]
        down = f"theirs 1 {256 + button} 1 1"
        kept = [f"theirs 2 {SENSOR} 4 0", *(line for _ in range(20) for line in (down, "run 200"))]
        assert moved(ball_half(AWAKE, *kept, "button 0"))[-1] == [(button, 1)]
        assert moved(ball_half(AWAKE, *kept, "run 2000"))[-1] == [(button, 1), (button, 0)]


def test_a_screen_that_missed_something_is_told_again(zmk_halves):
    """The other half may have been asleep, or out of reach. Nobody is there to read it once nobody types."""
    said = zmk_halves["rhs"](AWAKE, "layers 5", "run 21000", "idle", "run 60000", "awake", "run 10", module=NONE)
    assert said == ["other 2"] * 7


@pytest.mark.parametrize("side", ["lhs", "rhs"])
def test_a_screen_that_doesnt_answer_stops_neither_the_knob_nor_the_half(zmk_halves, side):
    turns = [line for _ in range(20) for line in (f"turn {CLICK}", "run 50")]
    said = zmk_halves[side]("mute 1", AWAKE, *turns, "run 30000", "runs", "run 60000", "runs", module=SCREEN)
    assert said[:20] == ["clicks 1"] * 20 and said[-1] == [0]


def test_a_knob_that_stands_between_two_clicks_when_the_half_starts(zmk_halves):
    """Where the clicks are is something that its contacts say, and not where it was first seen."""
    once = ("turn 1", "run 100")
    between = (AWAKE, "sleep", *once, "awake", "run 100")
    assert zmk_halves["lhs"](*between, *once * CLICK, module=KNOB) == []
    assert zmk_halves["lhs"](*between, *once * (2 * CLICK - 1), module=KNOB) == ["clicks 1"]


@pytest.mark.parametrize("module", [KNOB, SCREEN, FOUR, SWITCHES, LARGE, SLIDERS, DIAL, TOUCH, NONE, "unknown"])
def test_no_line_is_left_floating(zmk_halves, module):
    """A half listens to none that nothing holds: that costs a battery something, and nobody would notice."""
    assert zmk_halves["lhs"]("run 20000", "floats", "sleep", "floats", module=module) == [[0], [0]]


def test_any_key_of_a_module_wakes_a_half_that_sleeps(zmk_halves):
    """Also while something lies on another one, which may wake it once when it is taken away."""
    first, second = (press(key) for key in IN_READING_ORDER[:2])
    assert zmk_halves["lhs"](AWAKE, "sleep", "run 1000", first, "run 10", module=FOUR) == ["woken"]
    said = zmk_halves["lhs"](AWAKE, first, "run 50", "sleep", "run 1000", "fed", second, "run 10", module=FOUR)
    assert said == ["key 59 1", [4], "woken"]
    said = zmk_halves["lhs"](AWAKE, first, "run 50", "sleep", "run 1000", press(IN_READING_ORDER[0], "release"), "run 10", module=FOUR)
    assert said == ["key 59 1", "woken"]

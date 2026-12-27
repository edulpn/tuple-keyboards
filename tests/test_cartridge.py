"""Cartridges: the description as a file and as bytes, and the firmware's C code for them, run on the computer against a simulated
memory chip, bus, trackball, trackpad, knobs and keys (tests/cartridge)."""
import os
import pty
import random
import re
import select
import subprocess
import sys
import threading
import tty
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest

from tuple_kb import cartridge as tool
from tuple_kb.core import cartridge
from tuple_kb.core.cartridge import DescriptionError, actions, crc16, decode, encode, parse

ROOT = Path(__file__).parents[1]
CORE = ROOT / "tuple_kb" / "build" / "firmware" / "cartridge" / "core"
BENCH = Path(__file__).parent / "cartridge"
GPIO1, GPIO2, SCLK, MOSI, MISO, CS = range(6)
OUT = ("unplug", "run 600")
TRANSPARENT = 1                                 # QMK's KC_TRNS

NUMBER_PAD = """
name = "Number pad"
button = true

[keys]
columns = ["GPIO1", "GPIO2", "SCLK", "CS"]
rows = ["ROW0", "ROW1", "ROW3"]

[[knobs]]
lines = ["MOSI", "MISO"]
pulses = 24
detents = 24

[layers.base]
keys = "7 8 9 Bksp  4 5 6 LCtrl+C  1 2 3 @fn"
button = "Mouse1"
knobs = [["Left", "Right"]]

[layers.fn]
keys = "F7 F8 F9 ___  F4 F5 F6 Mute  F1 F2 F3 ___"
"""
STICK = """
name = "Stick"
[[axes]]
line = "GPIO1"
moves = "x"
speed = 50
[[axes]]
line = "GPIO2"
moves = "scroll-y"
reversed = true
"""
REGISTERS = """
name = "Some sensor"
[sensor]
kind = "registers"
address = 0x63
start = [[0x10, 0x01], 20, [0x11, 0x07, 0x08]]
read = 0x20
count = 4
x = 0
y = 2
value-bytes = 2
after = [[0x30, 0x05]]
"""


def module(name):
    return encode(cartridge.load(ROOT / "plugins" / "modules" / name / "cartridge.toml"))


KNOB, TRACKPAD, TRACKBALL = map(module, ("knob_ec11", "trackpad_tps43", "trackball_34"))
PAD = encode(parse(NUMBER_PAD))


# ---- the file

@pytest.mark.parametrize("old, new, problem", [
    ('"GPIO2", "SCLK", "CS"', '"GPIO2", "SCLK", "MOSI"', "knobs[0]: MOSI is already used by keys.columns"),
    ('"SCLK", "CS"', '"SCLK", "COL1"', "keys.columns: 'COL1' is not one of the cartridge's lines: GPIO1, GPIO2, SCLK, MOSI, MISO, CS"),
    ('"ROW3"', '"ROW5"', "keys.rows: 'ROW5' is not a row: ROW0, ROW1, ROW2, ROW3, ROW4"),
    ('"ROW3"', '"ROW1"', "keys.rows: one of them is there twice"),
    ("pulses = 24", "pulses = 25", "knobs[0]: 25 pulses don't fit 24 detents: four times the pulses is a multiple of the detents"),
    ("pulses = 24", 'pulses = "24"', "knobs[0].pulses: '24' is not a whole number"),
    ("pulses = 24\n", "", "knobs[0]: pulses missing"),
    ("4 5 6", "4 5", "layers.base.keys: 11 keys, and the cartridge has 12"),
    ("7 8 9", "7 8 Nine", "layers.base: a cartridge can't have a key called 'Nine'"),
    ("LCtrl+C", "LCtrl+RShift+C", "layers.base: 'LCtrl+RShift+C' mixes the left and the right modifiers, which QMK can't"),
    ("@fn", "@numbers", "layers.base: there is no layer 'numbers': base, fn, system"),
    ("[layers.fn]", "[layers.lower]", "layers.lower: there is no such layer: base, fn, system"),
    ("button = true", "button = false", "layers.base.button: the cartridge has none, or 'button = true' is missing"),
    ("button = true", "buton = true", "'buton' is not one of axes, button, keys, knobs, layers, lights, name, pointer, sensor"),
    ('[["Left", "Right"]]', '[["Left"]]', "layers.base.knobs: turned left and turned right, for each of the 1 knobs"),
    ('name = "Number pad"', "", "name: missing"),
    ('"Number pad"', f'"{"n" * 33}"', "name: 1 to 32 bytes, not 33"),
    ("[keys]", "[[keys]]", "keys: this is a table of its own, below a line [keys] with single brackets"),
    ("[[knobs]]", "[knobs]", "knobs: each is a table of its own, below a line [[knobs]] with double brackets"),
    ("[layers.base]", "[[layers.base]]", "layers.base: this is a table of its own, below a line [layers.base] with single brackets"),
    ('button = "Mouse1"', "button = 1", "layers.base.button: 1 is not a text"),
    ('[["Left", "Right"]]', "[[1, 2]]", "layers.base.knobs: turned left and turned right, for each of the 1 knobs"),
    ('[["Left", "Right"]]', "2", "layers.base.knobs: turned left and turned right, for each of the 1 knobs"),
])
def test_a_mistake_is_named_with_its_place(old, new, problem):
    assert NUMBER_PAD.count(old) == 1
    with pytest.raises(DescriptionError, match=re.escape(problem)):
        parse(NUMBER_PAD.replace(old, new))


@pytest.mark.parametrize("old, new, problem", [
    ("address = 0x63", "address = 0x50", "sensor.address: 0x50 is the memory chip's"),
    ("y = 2", "y = 3", "sensor.y: 0 to 2, not 3"),
    ("20,", "300,", "sensor.start[1]: a wait in ms: 1 to 255, not 300"),
    ('kind = "registers"', 'kind = "pmw3610"', "sensor: 'address' is not one of cpi, kind, speed, turn"),
    ('kind = "registers"', 'kind = "adns"', "sensor.kind: 'adns' is not one of pmw3610, iqs5xx, registers"),
    ("[sensor]", "[[sensor]]", "sensor: this is a table of its own, below a line [sensor] with single brackets"),
    ("read = 0x20", "read = 0x20\ncpi = 400", "sensor: 'cpi' is not one of"),
    ("read = 0x20\n", "", "sensor: read missing"),
])
def test_a_mistake_in_a_sensor_is_too(old, new, problem):
    with pytest.raises(DescriptionError, match=re.escape(problem)):
        parse(REGISTERS.replace(old, new))


@pytest.mark.parametrize("text", [NUMBER_PAD, STICK, REGISTERS])
def test_the_bytes_say_the_same_as_the_file(text):
    given, back = parse(text), decode(encode(parse(text)))
    assert [knob.steps for knob in back.knobs] == [knob.steps for knob in given.knobs]
    assert replace(back, knobs=()) == replace(given, knobs=())


def test_two_axes_cant_move_the_same():
    with pytest.raises(DescriptionError, match=re.escape("axes[1].moves: another axis already moves x")):
        parse(STICK.replace("scroll-y", "x"))


def test_the_checksum_is_the_usual_one():
    assert crc16(b"123456789") == 0x29B1


def test_the_action_names_are_those_of_the_keymaps():
    from tuple_kb.build.firmware import keycodes
    assert {*actions.KEYBOARD, *actions.CONSUMER, *actions.MOUSE, actions.BELOW, actions.NOTHING} <= keycodes.NAMES
    assert set(actions.KEYBOARD) | set(actions.CONSUMER) == set(keycodes.KEYS), "every key can be on a cartridge"


# ---- the firmware's code

@pytest.fixture(scope="session")
def bench(tmp_path_factory):
    return built(CORE, tmp_path_factory.mktemp("bench"))


STRICT = ("-std=gnu11", "-g", "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter", "-fsanitize=address,undefined",
          "-fno-sanitize-recover=all")


def built(core, folder):
    sources = sorted([*core.glob("*.c"), *BENCH.glob("*.c")])
    subprocess.run(["gcc", *STRICT, "-I", core, "-I", BENCH, "-o", folder / "bench", *sources], check=True, timeout=60)
    return folder / "bench"


def told(bench, *commands, turned=False):
    """What the code answers to each command that asks something."""
    done = subprocess.run([bench, "turned" if turned else "lhs"], input="\n".join(commands) + "\n", capture_output=True, encoding="utf-8",
                          errors="replace", timeout=60)
    assert not done.stderr, done.stderr
    return [line.strip() for line in done.stdout.splitlines()]


def plug(kind, data, ms=1500):
    return [f"plug {kind} {data.hex()}", f"run {ms}"]


def state(answer):
    return answer.split()[3]


def numbers(answer):
    return [int(one) for one in answer.split()]


def damaged(data, at, value=0x55):
    return data[:at] + bytes([data[at] ^ value]) + data[at + 1:]


def with_crc(body, form=1):
    head = b"TC" + bytes((form, 0)) + (len(body) + 8).to_bytes(2, "little")
    return head + crc16(head + body).to_bytes(2, "little") + body


def test_a_cartridge_starts_and_stops_without_a_restart(bench):
    said = told(bench, "run 600", "state", "lines", *plug("keys", PAD), "state", "unplug", "run 600", "state", "lines")
    assert said == ["cartridge 1 lhs none 0 0000", "------", f"cartridge 1 lhs running {len(PAD)} {PAD[7]:02x}{PAD[6]:02x} Number pad",
                    "cartridge 1 lhs none 0 0000", "------"]


def test_unplugging_releases_every_key(bench):
    keys = [f"press {column} {row}" for column in (GPIO1, CS) for row in (0, 3)]
    assert told(bench, *plug("keys", PAD), *keys, "keys", "unplug", "run 600", "keys") == ["0 3 8 11", ""]


@pytest.mark.parametrize("turned", [False, True])
def test_unplugging_stops_the_pointer_and_its_button(bench, turned):
    said = told(bench, *plug("pad", TRACKPAD), "pad 2 0 1 0 0", "run 20", "pointer", "unplug", "run 600", "pointer", turned=turned)
    assert [numbers(one)[4] for one in said] == [1, 0]


def test_another_kind_takes_over(bench):
    """Every pair of kinds. The bench stops when a line is driven that the next cartridge could short."""
    kinds = {"keys": PAD, "ball": TRACKBALL, "pad": TRACKPAD, "i2c": encode(parse(REGISTERS))}
    commands = [one for first in kinds for second in kinds
                for one in (*plug(first, kinds[first]), "state", *OUT, *plug(second, kinds[second]), "state", *OUT)]
    assert {state(one) for one in told(bench, *commands)} == {"running"}


def test_a_quick_swap_is_noticed_by_the_description(bench):
    """Between two looks the chip changed: the checksum in the header did too."""
    said = told(bench, *plug("keys", PAD), "press 0 0", *plug("keys", KNOB), "state", "keys")
    assert said[0].endswith("Rotary knob (EC11)") and said[1] == ""


@pytest.mark.parametrize("data, expected", [
    (b"\xFF" * 64, "blank"), (b"\0" * 64, "blank"), (b"TC", "newer"),
    (damaged(PAD, 7), "damaged"), (damaged(PAD, 20), "damaged"), (damaged(PAD, len(PAD) - 1), "damaged"),
    (PAD[:32] + b"\xFF" * (len(PAD) - 32), "damaged"),              # half written
    (damaged(PAD, 5, 0x40), "damaged"), (damaged(PAD, 4, 0xFF), "damaged"),
    (with_crc(b"\x01\x01x", form=2), "newer"), (with_crc(bytes((6, 6, 9, 0, 100, 0, 0, 0))), "newer"),
    (with_crc(bytes((10, 4, 0, 6, 0, 0))), "newer"),
    (with_crc(b"\x01\x20x"), "wrong"), (with_crc(b"\x01"), "wrong"),
    (with_crc(bytes((4, 3, 0, 0, 4))), "wrong"), (with_crc(bytes((4, 3, 0, 6, 4))), "wrong"), (with_crc(bytes((4, 3, 0, 1, 0))), "wrong"),
    (with_crc(bytes((2, 3, 1, 0, 5))), "wrong"), (with_crc(bytes((2, 3, 2, 0, 1))), "wrong"), (with_crc(bytes((2, 1, 0))), "wrong"),
    (with_crc(bytes((2, 1, 200))), "wrong"), (with_crc(bytes((10, 3, 0, 2, 4))), "wrong"), (with_crc(bytes((10, 4, 0, 5, 4, 0))), "wrong"),
    (with_crc(bytes((10, 1, 4))), "wrong"), (with_crc(bytes((6, 6, 3, 0, 100, 0, 0, 0))), "wrong"),
    (with_crc(bytes((6, 6, 1, 0, 0xFF, 0xFF, 0, 0))), "wrong"),
])
def test_a_bad_chip_does_nothing(bench, data, expected):
    said = told(bench, *plug("keys", data, 1504), "state", "lines")
    assert state(said[0]) in (expected, "reading") and set(said[1]) == {"-"}


def test_no_bytes_can_upset_it(bench):
    """Descriptions with a good checksum and random changes in them: the sanitizers stop at any wrong access."""
    dice, commands = random.Random(1), []
    for _ in range(400):
        body = bytearray(dice.choice((PAD, KNOB, encode(parse(STICK)), encode(parse(REGISTERS))))[8:])
        for _ in range(dice.randint(1, 4)):
            body[dice.randrange(len(body))] = dice.choice((0, 1, 2, 5, 6, 0x7F, 0xFF, dice.randrange(256)))
        commands += [*plug("i2c", with_crc(bytes(body)), 700), "state", "keys", "unplug", "run 510"]
    said = told(bench, *commands)
    assert {state(one) for one in said if one.startswith("cartridge")} >= {"running", "wrong"}


def test_what_it_doesnt_know_is_skipped(bench):
    data = with_crc(PAD[8:] + b"\xC8\x03abc")
    said = told(bench, *plug("keys", data), "state", "press 0 0", "keys")
    assert state(said[0]) == "running" and said[1] == "0"


def test_a_single_missed_answer_doesnt_release_the_keys(bench):
    assert told(bench, *plug("keys", PAD), "press 0 0", "busy 1", *["run 500", "keys"] * 3) == ["0"] * 3


def test_a_bus_without_a_cartridge_costs_little(bench):
    """Two tries a second, and each gives up after 2 ms."""
    before, after = map(int, told(bench, "run 1000", "bus", "run 10000", "bus"))
    assert 18 <= after - before <= 21


def test_every_key_has_its_action_on_either_half(bench):
    slots = [*range(12), 30, 31, 32]
    said = told(bench, *plug("keys", PAD), *(f"effect 0 {slot}" for slot in slots),
                "effect 1 0", "effect 1 3", "effect 1 30", "effect 2 0", "effect 0 12", "effect 0 33")
    wanted = [actions.number(one) for one in "7 8 9 Bksp 4 5 6 LCtrl+C 1 2 3 @fn".split()]
    straight, turned = zip(*(tuple(tuple(numbers(part)) for part in one.split(", turned")) for one in said), strict=True)
    assert list(straight[:12]) == wanted and list(turned[:12]) == wanted[::-1], "a turned cartridge has its first key last"
    assert straight[12:15] == turned[12:15] == tuple(map(actions.number, ("Mouse1", "Left", "Right")))
    assert straight[15] == actions.number("F7")
    assert set(straight[16:]) == {(0, 0)}, "and what no layer mentions is left to the keymap"


def test_knobs_count_detents_both_ways_and_ignore_bounces(bench):
    right, left = [(0, 1), (0, 0), (1, 0), (1, 1)], [(1, 0), (0, 0), (0, 1), (1, 1)]

    def contacts(steps, a=MOSI, b=MISO):
        return [f"line {line} {value}" for step in steps for line, value in zip((a, b), step, strict=True)]
    bounce = [f"line {MOSI} {value}" for value in (0, 1, 0, 1, 0, 1)]
    said = told(bench, *plug("keys", PAD), *contacts(right * 3), "run 60", "knob 0", *contacts(left * 2), "run 60", "knob 0",
                *bounce, "run 60", "knob 0")
    assert said == ["3", "-2", "0"]
    said = told(bench, *plug("keys", KNOB), *contacts(right, GPIO1, GPIO2), "run 60", "knob 0")
    assert said == ["2"], "this knob has a detent at every other change"


def test_a_knob_that_went_in_between_two_detents_counts_them_all(bench):
    """A hand held it there. Once it has rested, each click counts, also back and forth."""
    def to(a, b):
        return [f"line {GPIO1} {a}", f"line {GPIO2} {b}"]
    rests = [((1, 1), ((0, 1), (0, 0))), ((0, 0), ((0, 1), (1, 1)))]            # from where, and by which contacts to the other
    clicks, at = [], 1
    for _ in range(6):                                                          # there and back, there and back
        between, there = rests[at][1]
        clicks += [*to(*between), "run 5", *to(*there), "run 400", "knob 0"]
        at = 1 - at
    said = told(bench, *to(0, 1), *plug("keys", KNOB), *to(0, 0), "run 400", "knob 0", *clicks)
    assert said[1:] == ["-1", "1"] * 3 or said[1:] == ["1", "-1"] * 3


@pytest.mark.parametrize("last", [["unplug"], []], ids=["taken out", "still there"])
def test_a_knob_that_is_lifted_out_doesnt_turn(bench, last):
    """It can rest with both contacts closed, and they open one after the other. That looks like a detent until the chip is gone too."""
    opens = [f"line {line} {value}" for value in (0, 1) for line in (GPIO1, GPIO2)][1:]
    said = told(bench, *plug("keys", KNOB), f"line {GPIO1} 0", *opens, *last, "run 60", "knob 0", "state")
    assert (said[0] != "0") == (not last)


def test_the_next_cartridge_is_seen_sooner_after_a_swap(bench):
    """A wireless half looks twice a second, or every 2 s when nobody types. After one was taken out it looks ten times a second."""
    def seen(after):
        return all("running" in told(bench, *plug("keys", PAD), "unplug", f"run {after + extra}", f"plug pad {TRACKPAD.hex()}", "run 120",
                                     "state")[-1] for extra in (0, 170, 340))
    assert seen(5000) and not seen(12000)


def test_an_open_contact_is_all_that_a_sleeping_knob_costs(bench):
    """A pull-up into a knob's closed contact would empty the battery. The columns stay: they wake the half."""
    awake, asleep = told(bench, *plug("keys", PAD), "lines", "sleep", "lines")
    assert (awake, asleep) == ("iiiiii", "iii--i")


def test_a_knob_with_its_own_pull_ups_gets_no_others(bench):
    """Its contacts rest closed at every other click. The controller's pull-ups would take 0.5 mA from a battery, its own 66 µA."""
    knob = parse('name = "Knob"\n[[knobs]]\nlines = ["GPIO1", "GPIO2"]\npulses = 15\ndetents = 30\npull-ups = true')
    own, others = told(bench, *plug("keys", encode(knob)), "pulls", *OUT, *plug("keys", PAD), "pulls")
    assert (own, others) == ("------", "++++++")


def test_a_sleeping_half_holds_no_line_of_a_sensor_high(bench):
    """Its 3.3 V is switched off then, and a line that is high would feed it."""
    awake, asleep = told(bench, *ball("lines", "sleep", "lines"))
    assert awake != asleep == "------"


# ---- the other half's description

def has(data):
    return f"other {len(data)} {data[6] | data[7] << 8:x}"


def gave(data, at, count=32):
    return f"gave {at} {data[at:at + count].hex()}"


def test_the_other_halfs_description_arrives_in_pieces(bench):
    """Some come twice, too early or never."""
    said = told(bench, "wants", has(PAD), "theirs", "wants", gave(PAD, 32), "wants", gave(PAD, 0), gave(PAD, 0), "wants",
                *(gave(PAD, at) for at in range(32, len(PAD), 32)), "wants", "theirs", has(PAD), "theirs", "other 0 0", "theirs", "wants")
    assert said == ["-", "-", "0", "0", "32", "-", "Number pad", "Number pad", "-", "-"]


def test_a_cartridge_that_changes_halfway_is_read_from_the_start(bench):
    whole = [gave(KNOB, at) for at in range(0, len(KNOB), 32)]
    assert told(bench, has(PAD), gave(PAD, 0), has(KNOB), "wants", *whole, "theirs") == ["0", "Rotary knob (EC11)"]


def test_damage_on_the_way_is_noticed(bench):
    bad = damaged(KNOB, len(KNOB) - 1)
    sent = [gave(bad, at) for at in range(0, len(bad), 32)]
    assert told(bench, has(KNOB), *sent, "theirs", "wants") == ["-", "0"]


# ---- the trackball: its sensor is upside down, and on the rhs the cartridge is as well

def ball(*commands, data=TRACKBALL):
    return [*plug("ball", data), *commands]


def test_the_trackballs_sensor_is_set_up(bench):
    performance, cpi = told(bench, *ball("get 0x11", "get 0x85"))
    assert (int(performance), int(cpi) * 200) == (13, 800)


@pytest.mark.parametrize("turned, way", [(False, -1), (True, 1)])
@pytest.mark.parametrize("x, y", [(1, 0), (0, 1), (-1, 0), (0, -1), (2047, -2047), (255, 256), (-256, -257)])
def test_every_size_of_movement_arrives(bench, turned, way, x, y):
    (moved,) = told(bench, *ball(f"move {x} {y}", "run 20", "pointer"), turned=turned)
    assert numbers(moved) == [way * x, way * y, 0, 0, 0]


def test_no_movement_gets_lost(bench):
    """It goes far enough for the counts to go round their 16 bits."""
    dice, commands, moved = random.Random(1), [], [0, 0]
    for _ in range(3000):
        x, y = dice.randint(-100, 200), dice.randint(-200, 100)
        moved = [moved[0] + x, moved[1] + y]
        commands += [f"move {x} {y}", f"run {dice.randint(0, 20)}"]
    (said,) = told(bench, *ball(*commands, "run 100", "pointer"))
    assert abs(moved[0]) > 2 ** 16
    assert [(one + 2 ** 15) % 2 ** 16 - 2 ** 15 for one in moved] == [-one for one in numbers(said)[:2]]


@pytest.mark.parametrize("pulled", [True, False], ids=["as it is", "without the pull-up"])
def test_a_ball_that_is_lifted_out_doesnt_throw_the_pointer(bench, tmp_path, pulled):
    """Its data line is open first, while MOTION still says that there is news."""
    if not pulled:
        core = tmp_path / "core"
        core.mkdir()
        for file in CORE.glob("*.[ch]"):
            (core / file.name).write_text(file.read_text().replace("port_input_high(DATA_IN);", "port_input(DATA_IN);"))
        bench = built(core, tmp_path)
    said = told(bench, *ball("move 5 5", "run 20", "pointer", "lift", "run 400", "pointer"))
    assert said[0] == said[1]


def test_speed_and_turn(bench):
    data = encode(parse('name = "b"\n[sensor]\nkind = "pmw3610"\nspeed = 50\nturn = 90'))
    (said,) = told(bench, *ball("move 101 0", "run 20", "move 0 1", "run 20", "move 1 0", "run 20", "pointer", data=data))
    assert numbers(said)[:2] == [0, 51], "to its right is towards the user, and halves add up"


def test_a_trackball_that_lost_its_power_is_set_up_again(bench):
    lost, found, moved = told(bench, *ball("power", "get 0x11", "run 1000", "get 0x11", "move 5 6", "run 20", "pointer"))
    assert (lost, found, numbers(moved)[:2]) == ("0", "13", [-5, -6])


def test_the_sensor_sleeps_with_the_keyboard(bench):
    assert told(bench, *ball("sleep", "get 0x3B")) == [str(0xE7)]


@pytest.mark.parametrize("old, new, found", [
    ("#define HALF_CLOCK 2 ", "#define HALF_CLOCK 1 ", "half a clock is too short"),
    ("    settings(true);\n    write(0x2D", "    write(0x2D", "a setting without the clock for it"),
    ("    port_wait_us(300);\n", "    port_wait_us(100);\n", "a setting before its clock runs"),
    ("#define STARTS_MS 200 ", "#define STARTS_MS 50 ", "talking to a sensor that is still starting"),
    ("    port_wait_us(12);\n", "", "the chip select ends a write too soon"),
    ("    port_wait_us(32);\n", "    port_wait_us(5);\n", "too soon after a write"),
    ("    port_wait_us(6);\n", "", "reading before the sensor has the answer"),
    ("    port_input(DATA_OUT);\n", "", "both ends drive the line"),
])
def test_a_driver_that_rushes_the_sensor_is_found(tmp_path, old, new, found):
    core = tmp_path / "core"
    core.mkdir()
    for file in CORE.glob("*.[ch]"):
        text = file.read_text()
        if file.name == "pmw3610.c":
            assert text.count(old) == 1
            text = text.replace(old, new)
        (core / file.name).write_text(text)
    assert found in told(built(core, tmp_path), *ball("move 1 1", "run 20", "pointer"))[-1]


# ---- the trackpad, and the other pointers

def test_the_trackpad_moves_taps_and_scrolls(bench):
    said = told(bench, *plug("pad", TRACKPAD), "pad 0 0 1 12 -7", "run 20", "pointer", "pad 1 0 0 0 0", "run 20", "pointer",
                "run 100", "pointer", "pad 0 1 0 0 0", "run 20", "pointer", "run 100", "pointer",
                "pad 0 2 2 0 100", "run 20", "pad 0 2 2 -180 80", "run 20", "pointer")
    assert [numbers(one) for one in said] == [
        [12, -7, 0, 0, 0], [12, -7, 0, 0, 1], [12, -7, 0, 0, 0], [12, -7, 0, 0, 2], [12, -7, 0, 0, 0], [12, -7, -2, -2, 0]]


@pytest.mark.parametrize("says, gestures", [("", (1, 3)), ("holds = true", (3, 3)), ("taps = false", (0, 2))])
def test_a_trackpad_only_has_the_gestures_that_are_wanted(bench, says, gestures):
    pad = encode(parse(f'name = "Pad"\n[sensor]\nkind = "iqs5xx"\n{says}'))
    assert tuple(map(int, told(bench, *plug("pad", pad), "get 0x6B7", "get 0x6B8"))) == gestures


def test_a_trackpad_that_lost_its_power_is_set_up_again(bench):
    said = told(bench, *plug("pad", TRACKPAD), "pad 2 0 1 0 0", "run 20", "power", "run 500", "pointer", "get 0x58E",
                "pad 0 0 1 3 4", "run 20", "pointer")
    assert numbers(said[0])[4] == 0 and int(said[1]) & 0x40 and numbers(said[2])[:2] == [3, 4]


def test_a_stick_moves_as_fast_as_it_leans(bench):
    rest = [f"volts {line} 500" for line in (GPIO1, GPIO2)]
    said = told(bench, *rest, *plug("keys", encode(parse(STICK))), "pointer", f"volts {GPIO1} 1012", "run 1000", "pointer",
                f"volts {GPIO1} 530", f"volts {GPIO2} 1012", "run 1000", "pointer")
    still, moved, scrolled = map(numbers, said)
    assert still == [0] * 5 and 480 <= moved[0] <= 520 and moved[1:] == [0] * 4, "half of 1000 counts a second, by its speed"
    assert scrolled[0] - moved[0] == 0 and 18 <= scrolled[3] <= 21, "30 of 512 is still at rest"


def test_a_stick_that_was_held_when_it_went_in_doesnt_drift(bench):
    said = told(bench, f"volts {GPIO1} 600", f"volts {GPIO2} 500", *plug("keys", encode(parse(STICK)), 300), f"volts {GPIO1} 512",
                "run 3000", "pointer", f"volts {GPIO1} 1023", "run 1000", "pointer")
    assert numbers(said[0]) == [0] * 5 and 480 <= numbers(said[1])[0] <= 520


def test_no_sensor_is_where_the_chip_is(bench):
    """Its writes would go into the description. The command refuses that too, so the byte is changed here."""
    data = bytearray(encode(parse(REGISTERS)))
    data[data.index(0x63)] = 0x50
    data[6:8] = crc16(bytes(data[8:]), crc16(bytes(data[:6]))).to_bytes(2, "little")
    assert "wrong" in told(bench, *plug("i2c", bytes(data)), "state")[0]


def test_a_sensor_that_only_the_description_knows(bench):
    data = encode(parse(REGISTERS))
    said = told(bench, *plug("i2c", data), "get 0x10", "get 0x11", "get 0x12", "get 0x30", "pointer",
                "register 0x20 0xFE", "register 0x21 0xFF", "register 0x22 0x03", "run 8", "pointer")
    assert said[:4] == ["1", "7", "8", "5"]
    before, after = numbers(said[4]), numbers(said[5])
    assert [b - a for a, b in zip(before, after, strict=True)] == [-2, 3, 0, 0, 0]


def test_a_sensor_and_a_wheel_work_together(bench):
    data = encode(parse(REGISTERS + '[[axes]]\nline = "GPIO1"\nmoves = "scroll-y"\n'))
    before, after = (numbers(one) for one in told(bench, "volts 0 512", *plug("i2c", data), "pointer", "register 0x20 5", "volts 0 1000",
                                                  "run 200", "pointer"))
    assert after[0] > before[0] and after[3] != before[3]


def test_a_stick_behind_registers(bench):
    text = REGISTERS.replace("value-bytes = 2", "leans = 128\nunsigned = true").replace("y = 2", "y = 1")
    said = told(bench, "register 0x20 128", "register 0x21 128", *plug("i2c", encode(parse(text))), "pointer",
                "register 0x21 0", "run 500", "pointer")
    assert numbers(said[0]) == [0] * 5 and numbers(said[1])[0] == 0 and -520 <= numbers(said[1])[1] <= -480


# ---- under QMK, between the halves

STEP = 64                                       # of the trackball's description


def under_qmk(folder, name, *sources):
    """A program from some of our files for QMK, and the stand-in for the rest of it."""
    program = folder / name
    subprocess.run(["gcc", *STRICT, '-DQMK_KEYBOARD_H="quantum.h"', "-I", BENCH / "qmk", "-I", CORE.parent, "-I", CORE, "-o", program,
                    *(CORE.parent / "qmk" / source for source in sources), BENCH / "qmk" / f"{name}.c"], check=True, timeout=60)
    return program


@pytest.mark.parametrize("held_for, scl_held, wanted", [
    (0, 0, [1, 1, 0]),                          # nothing is wrong
    (4, 0, [1, 1, 4]),                          # a chip that was interrupted in a byte
    (99, 0, [0, 0, 9]), (0, 1, [0, 0, 0]),      # a short: the driver, which would wait for it, isn't even asked
])
def test_a_bus_that_is_held_low(tmp_path, held_for, scl_held, wanted):
    program = under_qmk(tmp_path, "bus", "port.c")
    done = subprocess.run([program, str(held_for), str(scl_held)], capture_output=True, text=True, check=True, timeout=10)
    *said, us, scl_is_the_drivers = numbers(done.stdout)
    assert said == wanted and us <= 100 and scl_is_the_drivers


@pytest.fixture(scope="session")
def halves(tmp_path_factory):
    program = under_qmk(tmp_path_factory.mktemp("qmk"), "halves", "pointing.c", "effects.c", *sorted(CORE.glob("*.c")))

    def run(*commands):
        done = subprocess.run([program], input="\n".join(commands), capture_output=True, text=True, timeout=60)
        assert done.returncode == 0 and not done.stderr, done.stderr
        return [numbers(line) for line in done.stdout.splitlines()]
    return run


def test_nothing_gets_lost_between_the_halves(halves):
    """The halves look at their own pace, and the ball goes far enough for the counts to go round their 16 bits."""
    dice, commands, moved = random.Random(1), ["look 1 1", "send"], [0, 0]
    for _ in range(8000):
        what = dice.random()
        if what < 0.4:
            x, y = dice.randint(-100, 200), dice.randint(-200, 100)
            moved = [moved[0] + x, moved[1] + y]
            commands.append(f"look {x} {y}")
        else:
            commands.append("look 0 0" if what < 0.6 else "send")
    reports = halves(*commands, "send")
    assert abs(moved[0]) > 2 ** 16 and abs(moved[1]) > 2 ** 16
    assert [sum(report[i] for report in reports) for i in (0, 1)] == moved
    assert all(report[2:] == [0, 0] for report in reports)


@pytest.mark.parametrize("meanwhile", [("look 0 0", "send"), ()], ids=["still", "moving"])
def test_a_half_that_restarts_doesnt_throw_the_pointer(halves, meanwhile):
    """Also when the ball moves at once, so that the other half never sees it at 0, 0."""
    reports = halves(*["look 2000 900", "send"] * 2, "restart", *meanwhile, "look 7 7", "send", "look 1 2", "send")
    assert reports[-1][:2] == [1, 2] and {tuple(report) for report in reports[2:-1]} == {(0,) * 4}


def test_what_moves_while_the_computer_sleeps_doesnt_count(halves):
    """QMK asks for no reports then, and the desk may have been bumped."""
    reports = halves("look 1 1", "send", "wait 100", "look 30 0", "send", "wait 60000", "look 300 40", "send", "look 2 3", "send")
    assert [report[:2] for report in reports] == [[0, 0], [30, 0], [0, 0], [2, 3]]


def test_a_long_silence_doesnt_scroll_the_wrong_way(halves):
    """The link can fail while the ball rolls on. What piles up is dropped, and not sent as a jump."""
    reports = halves(f"plug {TRACKBALL.hex()}", "look 1 1", "send", "fn 1", *["look 0 2000"] * 5, "send", f"look 0 {STEP}", "send")
    assert reports[1:] == [[0] * 4, [0, 0, 0, -1]]


def test_the_ball_scrolls_while_fn_is_held(halves):
    """Towards you is down, and what is less than a step waits for the rest of it."""
    steps = [f"look {STEP // 4} {STEP // 4}", "send"] * 9
    reports = halves(f"plug {TRACKBALL.hex()}", "look 1 1", "send", "fn 1", *steps, "fn 0", "look 12 0", "send")
    assert [sum(report[i] for report in reports[:-1]) for i in range(4)] == [0, 0, 2, -2]
    assert reports[-1] == [12, 0, 0, 0]


def test_the_ball_scrolls_straight_when_it_rolls_nearly_so(halves):
    """10 degrees off, then the other way: across, once it goes there for a few steps."""
    ready = (f"plug {TRACKBALL.hex()}", "look 1 1", "send", "fn 1")
    down, across = ([f"look {x} {y}", "send"] * 40 for x, y in ((4, 23), (23, 4)))
    reports = halves(*ready, *down, *across)[1:]
    assert [sum(report[i] for report in reports[:40]) for i in (2, 3)] == [0, -14]
    assert sum(report[2] for report in reports[40:]) >= 10 and sum(report[3] for report in reports[40:]) >= -2


@pytest.mark.parametrize("press, let_go", [("button 1", "button 0"), ("hold 1", "hold 0")], ids=["a key", "a cartridge"])
def test_the_ball_drags_while_a_button_is_held(halves, press, let_go):
    """The middle button, for one, is on the same layer that scrolls."""
    move = (f"look {STEP} 0", "send")
    ready = (f"plug {TRACKBALL.hex()}", "look 1 1", "send", "fn 1")
    assert halves(*ready, *move, press, *move, let_go, *move)[1:] == [[0, 0, 1, 0], [STEP, 0, 0, 0], [0, 0, 1, 0]]


def test_a_button_is_let_go_of_when_the_link_is_lost(halves):
    ready = (f"plug {TRACKPAD.hex()}", "look 1 1", "send", "hold 1", "buttons")
    assert halves(*ready, "link 0", "buttons", "link 1", "buttons")[1:] == [[1], [0], [1]]


@pytest.mark.parametrize("module", [TRACKPAD, TRACKBALL], ids=["trackpad", "ball"])
@pytest.mark.parametrize("key, moves", [(0x04, 0), (0xE0, 5), (0xD1, 5)], ids=["a letter", "Ctrl", "a mouse button"])
def test_a_pointer_is_left_alone_while_somebody_types(halves, key, module, moves):
    """A hand on the keys brushes it. Ctrl and the buttons are pressed to go with it."""
    ready = (f"plug {module.hex()}", "look 1 1", "send", "wait 300")
    during, after = halves(*ready, f"type {key}", "wait 50", "look 5 0", "send", "wait 200", "look 5 0", "send")[1:]
    assert (during[0], after[0]) == (moves, 5)


def test_a_tap_while_typing_is_no_click(halves):
    """Not even once the time is over, if the finger is still there. A drag that had begun goes on being held."""
    ready = (f"plug {TRACKPAD.hex()}", "look 1 1", "send")
    tap = halves(*ready, "type 4", "hold 1", "buttons", "wait 300", "buttons", "hold 0", "buttons", "hold 1", "buttons")
    assert tap[1:] == [[0], [0], [0], [1]]
    assert halves(*ready, "hold 1", "buttons", "type 4", "buttons", "hold 0", "buttons")[1:] == [[1], [1], [0]]


def test_a_key_that_is_held_while_its_cartridge_goes_is_released(halves):
    """QMK asks what a key is again when it is released, and what it gets has to be what was pressed."""
    said = halves(f"plug {PAD.hex()}", "press 8 9", "unplug", "release 8 9", "press 8 9", "release 8 9")
    first = actions.KEYBOARD["7"]
    assert said == [[first], [first], [TRANSPARENT], [TRANSPARENT]], "a turned pad has its first key at the last row and column"


def test_every_kind_of_effect_has_its_keycode(halves):
    """From QMK's own list. The knob is the rhs's first one, and the push button is at row 4 and column 1 of every half."""
    said = halves(f"plug {PAD.hex()}", "press 6 6", "press 6 9", "press 9 1", "turn 3 0", "turn 3 1", "press 5 6", "press 0 6",
                  f"plug {KNOB.hex()}", "press 9 1", "turn 3 1")
    four, left, right = (actions.KEYBOARD[name] for name in ("4", "Left", "Right"))
    control_c, mouse, while_held_fn, mute, louder = 0x0106, 0xD1, 0x5221, 0xA8, 0xA9
    assert [one for (one,) in said] == [control_c, four, mouse, left, right, while_held_fn, TRANSPARENT, mute, louder]


# ---- writing the chip

def test_the_chip_is_written_and_read_back_over_the_serial_port(bench):
    """From the last page to the first, as tuple_kb/cartridge.py does: until the header is there, nothing starts."""
    pages = [f"serial w {at:04x} {PAD[at:at + 32].hex()}" for at in range(0, len(PAD), 32)][::-1]
    said = told(bench, *plug("keys", b"\xFF" * 32), *pages[:-1], "run 600", "state", pages[-1], "run 1000", "state",
                "serial r 0000 20", "serial r 0 40", "serial w 0010 " + "00" * 32, "serial w 0 0g",
                "serial hello", "serial " + "x" * 90)
    assert said[:len(pages) - 1] == ["ok"] * (len(pages) - 1)
    after = said[len(pages) - 1:]
    assert state(after[0]) in ("blank", "reading") and after[1] == "ok" and after[2].endswith("Number pad")
    assert after[3] == f"0000 {PAD[:32].hex()}"
    assert after[4:] == ["error: 1 to 20 bytes", "error: not written", "error: not hexadecimal", "error: ?, r or w", "error: too long"]


def test_a_chip_that_isnt_there_cant_be_written(bench):
    assert told(bench, "serial w 0000 00", "serial r 0000 01") == ["error: not written", "error: no chip"]


@pytest.mark.parametrize("turned, half", [(False, "lhs"), (True, "rhs")])
def test_a_chip_can_be_written_in_either_half(bench, turned, half):
    """And the half says which one it is."""
    pages = [f"serial w {at:04x} {PAD[at:at + 32].hex()}" for at in range(0, len(PAD), 32)][::-1]
    *_, status = told(bench, *plug("keys", b"\xFF" * 32), *pages, "run 1000", "serial ?", turned=turned)
    assert status == f"cartridge 1 {half} running {len(PAD)} {PAD[7]:02x}{PAD[6]:02x} Number pad"


@contextmanager
def half_on_usb(bench, side):
    """The bench behind a serial port, with a blank trackpad cartridge: its path, for tuple_kb/cartridge.py."""
    ours, theirs = pty.openpty()
    tty.setraw(theirs)
    with subprocess.Popen([bench, side], stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0) as run:
        run.stdin.write(f"plug pad {'ff' * 32}\nrun 600\n".encode())
        stopped = threading.Event()

        def pass_on():
            rest = b""
            while not stopped.is_set():
                if select.select([ours], [], [], 0.05)[0]:
                    *lines, rest = (rest + os.read(ours, 256)).split(b"\n")
                    for line in lines:
                        run.stdin.write(b"run 300\nserial " + line + b"\n")
                        os.write(ours, run.stdout.readline())
        thread = threading.Thread(target=pass_on)
        thread.start()
        yield os.ttyname(theirs)
        stopped.set()
        thread.join()
        run.stdin.close()
    os.close(ours)
    os.close(theirs)


@pytest.fixture
def keyboard(bench):
    with half_on_usb(bench, "lhs") as path:
        yield path


def test_the_command_tells_the_halves_apart(bench, keyboard, capsys, monkeypatch):
    """A wireless keyboard with both halves on USB."""
    with half_on_usb(bench, "turned") as rhs:
        monkeypatch.setattr(tool, "PORTS", (keyboard, rhs))
        file = str(ROOT / "plugins" / "modules" / "trackpad_tps43" / "cartridge.toml")
        assert tool.main(["write", file]) == 1
        assert "which one?" in capsys.readouterr().err
        assert tool.main(["write", "--half", "rhs", file]) == 0
        assert f"{rhs}: the rhs" in capsys.readouterr().out
        assert tool.main(["read", "--half", "lhs"]) == 1, "the other one is still blank"
        assert "there is no description in this" in capsys.readouterr().err


def test_a_description_is_written_and_read_by_the_command(keyboard, capsys, monkeypatch):
    file = ROOT / "plugins" / "modules" / "trackpad_tps43" / "cartridge.toml"
    monkeypatch.setattr(tool, "PORTS", (keyboard,))
    assert tool.main(["write", str(file)]) == 0
    assert "running" in capsys.readouterr().out
    assert tool.main(["read", "--port", keyboard]) == 0
    assert "iqs5xx" in capsys.readouterr().out


def test_the_command_says_what_is_wrong(keyboard, tmp_path, capsys, monkeypatch):
    assert tool.main(["read", "--port", keyboard]) == 1
    assert "there is no description in this" in capsys.readouterr().err
    monkeypatch.setattr(tool, "PORTS", ("/dev/nothing*",))
    assert tool.main(["read"]) == 1
    assert "no keyboard answers" in capsys.readouterr().err
    bad = tmp_path / "bad.toml"
    bad.write_text(NUMBER_PAD.replace("pulses = 24", "pulses = 25"))
    assert tool.main(["encode", str(bad), str(tmp_path / "bad.bin")]) == 1
    assert "knobs[0]: 25 pulses" in capsys.readouterr().err


def test_a_cable_that_is_pulled_out_ends_the_command():
    ours, theirs = pty.openpty()
    port = tool.Port(os.ttyname(theirs))
    os.close(theirs)
    threading.Timer(0.2, os.close, (ours,)).start()
    with pytest.raises((tool.ChipError, OSError)):
        port.ask("?")
    port.close()


@pytest.mark.parametrize("record", [
    bytes((6, 8)) + bytes(8), bytes((6, 7, 9)) + bytes(6), bytes((10, 1, 5)), bytes((1, 1, 0xFF)), b"\x04\x04",
], ids=["a longer sensor", "another sensor", "another layer", "a name in no alphabet", "cut off"])
def test_a_description_of_another_version_is_no_crash(record):
    body = record if record[0] == 1 else b"\x01\x01x" + record
    head = b"TC\x01\x00" + (8 + len(body)).to_bytes(2, "little")
    with pytest.raises(DescriptionError, match="doesn't know"):
        decode(head + crc16(head + body).to_bytes(2, "little") + body)


def test_a_port_that_another_program_has_doesnt_stop_the_command(keyboard, tmp_path, capsys, monkeypatch):
    """A plain file is no terminal, and a folder can't be opened for writing at all."""
    (tmp_path / "file").touch()
    others = str(tmp_path / "file"), str(tmp_path)
    monkeypatch.setattr(tool, "PORTS", (*others, keyboard))
    assert tool.main(["write", str(ROOT / "plugins" / "modules" / "trackpad_tps43" / "cartridge.toml")]) == 0
    monkeypatch.setattr(tool, "PORTS", others)
    assert tool.main(["read"]) == 1
    said = capsys.readouterr().err
    assert "no keyboard answers" in said and all(f"{other}: " in said for other in others)


def test_the_command_says_that_a_sensor_is_silent(keyboard, capsys, monkeypatch):
    """The bay has a trackpad in it, and gets the description of a trackball."""
    monkeypatch.setattr(tool, "STARTING", 2.0)
    assert tool.main(["write", "--port", keyboard, str(ROOT / "plugins" / "modules" / "trackball_34" / "cartridge.toml")]) == 1
    said = capsys.readouterr().err
    assert " silent " in said and "sensor doesn't answer" in said


def test_a_computer_without_serial_ports_can_still_encode(tmp_path):
    """Windows has no termios."""
    code = "import sys; sys.modules.update(termios=None, tty=None); from tuple_kb.cartridge import main; sys.exit(main(sys.argv[1:]))"
    file, into = ROOT / "plugins" / "modules" / "knob_ec11" / "cartridge.toml", tmp_path / "knob.bin"
    assert subprocess.run([sys.executable, "-c", code, "encode", file, into], cwd=ROOT).returncode == 0 and into.stat().st_size
    done = subprocess.run([sys.executable, "-c", code, "read", "--port", "COM3"], cwd=ROOT, capture_output=True, text=True)
    assert done.returncode == 1 and "needs macOS or Linux" in done.stderr


def test_a_description_can_be_encoded_to_a_file(tmp_path):
    (tmp_path / "pad.toml").write_text(NUMBER_PAD)
    assert tool.main(["encode", str(tmp_path / "pad.toml"), str(tmp_path / "pad.bin")]) == 0
    assert (tmp_path / "pad.bin").read_bytes() == PAD

import subprocess
import sys
from pathlib import Path

from tuple_kb.registry import load_plugins

ROOT = Path(__file__).parents[1]


def run(*args):
    return subprocess.run([sys.executable, "-m", "tuple_kb", *args], cwd=ROOT, capture_output=True, text=True)


def test_resolve_shows_every_build():
    done = run("resolve", "tuple58")
    assert done.returncode == 0, done.stderr
    assert [line for line in done.stdout.splitlines() if line.startswith("Tuple58")] == [
        f"Tuple58, build {build} ({firmware})" for end in ("", "-trackball")
        for build, firmware in ((f"wired{end}", "qmk"), (f"wired-rgb{end}", "qmk"), (f"wireless{end}", "zmk"))]


def test_resolve_takes_every_keyboard_when_none_is_named():
    assert run("resolve", "tuple58").stdout in run("resolve").stdout


def test_resolve_shows_one_build():
    done = run("resolve", "tuple58", "--build", "wireless")
    assert done.returncode == 0, done.stderr
    assert "P1.01" in done.stdout and "close: COL5" in done.stdout and "wired" not in done.stdout


def test_a_design_that_does_not_resolve_fails_the_command():
    done = run("resolve", "tuple58", "--build", "telepathic")
    assert done.returncode == 2
    assert "no build 'telepathic' of tuple58: it has wired, " in done.stderr


def test_a_build_can_have_other_modules(tmp_path):
    done = run("firmware", "tuple58", "--build", "wired", "--lhs", "keys-choc4", "--out", str(tmp_path))
    assert done.returncode == 0, done.stderr
    assert [folder.name for folder in (tmp_path / "tuple58").iterdir()] == ["wired-lhs-keys-choc4"]
    done = run("resolve", "tuple58", "--lhs", "keys-choc4")
    assert done.returncode == 2 and "--lhs and --rhs need a keyboard and its --build" in done.stderr
    done = run("resolve", "tuple58", "--build", "wired", "--rhs", "a-harp")
    assert done.returncode == 1 and "a-harp" in done.stderr


def test_every_modules_board_can_be_ordered(tmp_path):
    done = run("order", "tuple58", "--out", str(tmp_path))
    assert done.returncode == 0, done.stderr
    boards = {file.name.removesuffix("-gerbers.zip") for file in tmp_path.rglob("*-gerbers.zip")}
    assert boards == {"tuple58-half-board", *(name for name, plugin in load_plugins().items() if plugin.carrier)}


def test_render_draws_every_board_from_both_sides_and_the_case(tmp_path):
    done = run("render", "tuple58", "--out", str(tmp_path))
    assert done.returncode == 0, done.stderr
    drawn = [Path(line) for line in done.stdout.splitlines()]
    boards = {f"{board}-{end}.png" for board, ends in (("half-board", ("lhs", "rhs")), ("knob-ec11", ("above", "below")),
                                                       ("keys-choc4", ("above", "below")), ("knob-oled", ("above", "below")),
                                                       ("trackpad-tps43", ("above", "below")),
                                                       ("trackball-34", ("above", "below")), ("screen-13", ("above", "below")),
                                                       ("sliders-4", ("above", "below")), ("switches-4", ("above", "below")),
                                                       ("dial-as5600", ("above", "below")),
                                                       ("own-controller", ("above", "below"))) for end in ends}
    assert {file.name for file in drawn} == boards | {"case.png", "case-front.png", "case-back.png", "case-apart.png", "keymap.svg"} | {
        "case-trackball-34.png", "case-front-trackball-34.png", "case-cut-trackball-34.png"}
    assert all(file.stat().st_size > 10_000 for file in drawn)


def test_the_output_repeats():
    assert run("resolve", "tuple58").stdout == run("resolve", "tuple58").stdout

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]


def run(*args):
    return subprocess.run([sys.executable, "-m", "tuple_kb", *args], cwd=ROOT, capture_output=True, text=True)


def test_resolve_shows_every_build():
    done = run("resolve", "tuple58")
    assert done.returncode == 0, done.stderr
    assert [line for line in done.stdout.splitlines() if line.startswith("Tuple58")] == [
        "Tuple58, build wired (qmk)", "Tuple58, build wired-rgb (qmk)", "Tuple58, build wireless (zmk)"]


def test_resolve_takes_every_keyboard_when_none_is_named():
    assert run("resolve", "tuple58").stdout in run("resolve").stdout


def test_resolve_shows_one_build():
    done = run("resolve", "tuple58", "--build", "wireless")
    assert done.returncode == 0, done.stderr
    assert "P1.01" in done.stdout and "close: COL5" in done.stdout and "wired" not in done.stdout


def test_a_design_that_does_not_resolve_fails_the_command():
    done = run("resolve", "tuple58", "--build", "telepathic")
    assert done.returncode == 1
    assert "[unknown] no build 'telepathic'" in done.stderr


def test_render_draws_every_board_from_both_sides(tmp_path):
    done = run("render", "tuple58", "--out", str(tmp_path))
    assert done.returncode == 0, done.stderr
    drawn = [Path(line) for line in done.stdout.splitlines()]
    assert {file.name.rsplit("-", 1)[0] for file in drawn} == {"half-board", "knob-ec11", "trackpad-tps43"}
    assert len(drawn) == 6 and all(file.stat().st_size > 10_000 for file in drawn)


def test_the_output_repeats():
    assert run("resolve", "tuple58").stdout == run("resolve", "tuple58").stdout

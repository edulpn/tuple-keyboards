"""Runs both halves of the wireless firmware on simulated chips that talk over simulated Bluetooth, with a cartridge that comes and goes in
each (bay.c), and checks what a simulated computer receives. .github/workflows/checks.yml builds what it needs.

    python3 run.py <folder with the simulator> <lhs> <rhs> <computer> <folder for what they say>
"""
import re
import subprocess
import sys
from pathlib import Path

MS = 41_000
MOST_LATE = 0.7              # seconds: from pulling a cartridge out to its keys being released, at two looks a second
KEYBOARD, MOUSE, SOUND = 8, 9, 12                       # bytes in their reports
DRIVEN = "currently being driven by the SOC"          # what the simulated chip says when something else moves such a pin


def keyboard(key: int) -> tuple[int, ...]:
    return (0, 0, key, 0, 0, 0, 0, 0)


def sound(key: int) -> tuple[int, ...]:
    return (key, *[0] * 11)


def mouse(buttons: int = 0, x: int = 0, y: int = 0) -> tuple[int, ...]:
    return (buttons, *x.to_bytes(2, "little", signed=True), *y.to_bytes(2, "little", signed=True), 0, 0, 0, 0)


ESCAPE, SEVEN, EIGHT, F7, RIGHT, LEFT, MUTE = 0x29, 0x24, 0x25, 0x40, 0x4F, 0x50, 0xE2
# What happens in the bays, and what the computer has to get: the report, and the seconds since the start at which it is due
WANTED = [
    ("a key of the lhs itself", keyboard(ESCAPE), 13.1), ("and its release", keyboard(0), 13.2),
    ("a key of a cartridge", keyboard(SEVEN), 14.1), ("its release", keyboard(0), 14.2),
    ("a knob to the right", keyboard(RIGHT), 14.5), ("its release", keyboard(0), 14.5),
    ("a knob to the left", keyboard(LEFT), 14.8), ("its release", keyboard(0), 14.8),
    ("a push button", mouse(1), 15.1), ("its release", mouse(), 15.2),
    ("the same key in another layer", keyboard(F7), 15.7), ("its release", keyboard(0), 15.8),
    ("a key for the sound", sound(MUTE), 16.15), ("its release", sound(0), 16.25),
    ("a key that is held", keyboard(EIGHT), 16.5), ("let go of by taking the cartridge out", keyboard(0), 17.0),
    ("a pointer, from another cartridge", mouse(0, 10, -4), 21.0),
    ("a key of a cartridge in the rhs, turned", keyboard(SEVEN), 27.1), ("its release", keyboard(0), 27.2),
    ("a knob in the rhs", keyboard(RIGHT), 28.0), ("its release", keyboard(0), 28.0),
    ("a key that is held in the rhs", keyboard(SEVEN), 29.0), ("let go of by taking the cartridge out", keyboard(0), 29.5),
    ("a pointer in the rhs, turned", mouse(0, -10, 4), 33.0),
    ("a key of a cartridge whose chip was written in the rhs", keyboard(SEVEN), 39.1), ("its release", keyboard(0), 39.2),
]
WRITTEN = "answer: cartridge 1 rhs running"             # the rhs's serial port, after that


def simulate(simulator: Path, lhs: Path, rhs: Path, computer: Path, logs: Path) -> dict[str, str]:
    """What each program says. All but the last are a device each, and that one is the air between them."""
    commands = {"lhs": [lhs, "-d=0"], "rhs": [rhs, "-d=1"], "computer": [computer, "-d=2", "-subscribe_to_pointer_report"],
                "air": [simulator / "bs_2G4_phy_v1", "-D=3", f"-sim_length={MS * 1000}"]}
    logs.mkdir(exist_ok=True)
    running = []
    for name, command in commands.items():
        with (logs / f"{name}.log").open("w") as log:
            running.append(subprocess.Popen([*map(str, command), "-s=tuple"], cwd=simulator, stdout=log, stderr=subprocess.STDOUT))
    for one in running:
        one.wait(timeout=600)
    return {name: (logs / f"{name}.log").read_text(errors="replace") for name in commands}


def reports(said: str) -> list[tuple[float, tuple[int, ...]]]:
    """When and what, without a report that says the same as the last one of its kind."""
    out, last = [], {KEYBOARD: keyboard(0), MOUSE: mouse(), SOUND: sound(0)}
    for minutes, seconds, rest in re.findall(r"@\d\d:(\d\d):(\d\d\.\d+)[^\n]*notify_func: payload\n([^\n]*)", said):
        data = tuple(int(one, 16) for one in re.findall(r"(?<= )[0-9a-f]{2}(?= )", rest.split("|")[0]))
        moves = len(data) == MOUSE and any(data[1:])
        if last.get(len(data), data) != data or moves:
            out.append((60 * int(minutes) + float(seconds), data))
        last[len(data)] = data if not moves else (data[0], *mouse()[1:])
    return out


def around(said: str, at: float) -> list[str]:
    """What a program says from 0.2 s before that time to 0.3 s after it."""
    lines = ((line, re.search(r"@\d\d:(\d\d):(\d\d\.\d+)", line)) for line in said.splitlines())
    return [line for line, time in lines if time and -0.2 < 60 * int(time[1]) + float(time[2]) - at < 0.3]


def problems(said: dict[str, str]) -> list[str]:
    found = reports(said["computer"])
    wrong = [f"the {half} drove a line of a cartridge with keys" for half in ("lhs", "rhs") if DRIVEN in said[half]]
    if WRITTEN not in said["rhs"]:
        wrong.append("the rhs doesn't say over its serial port that it runs what was written")
    for (what, wanted, due), (at, got) in zip(WANTED, found, strict=False):
        if got != wanted:
            wrong.append(f"{what}: {got} at {at:.3f} s instead of {wanted} at {due} s")
            return [*wrong, *around(said["lhs"], due), *around(said["rhs"], due)]
        if not -0.05 <= at - due <= MOST_LATE:
            wrong.append(f"{what}: at {at:.3f} s instead of {due} s")
        print(f"{at:7.3f} s  {what}")
    if len(found) != len(WANTED):
        wrong.append(f"{len(found)} reports instead of {len(WANTED)}")
    return wrong


def main() -> int:
    wrong = problems(simulate(*(Path(name).resolve() for name in sys.argv[1:])))
    print(*wrong, sep="\n")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())

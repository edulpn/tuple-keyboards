"""Puts a description into a cartridge's memory chip, over the USB cable of the half it is in: docs/module-description.md

    python3 -m tuple_kb.cartridge write plugins/modules/knob_ec11/cartridge.toml

It needs nothing but Python, and macOS or Linux for what goes over the cable. The other end is build/firmware/cartridge/core/serial.c."""
import argparse
import os
import re
import sys
import time
from collections.abc import Iterator
from glob import glob
from pathlib import Path
from pprint import pprint

from tuple_kb.core import cartridge
from tuple_kb.core.cartridge.binary import HEADER, length_of

PORTS = ("/dev/cu.usbmodem*", "/dev/ttyACM*")
PAGE = 32                                       # bytes the chip takes at once
PATIENCE = 1.0                                  # seconds, for an answer
STARTING = 5.0                                  # and for the cartridge to start: a wireless half that is idle looks every 2 s
HALVES = ("lhs", "rhs")
MEANS = {                                       # what isn't clear from the keyboard's own word for it
    "none": "no cartridge's chip answers: is one in that half, and does it lie flat?",
    "blank": "the chip has never been written",
    "newer": "the description uses something that this firmware doesn't know: put a newer one on both halves",
    "damaged": "the description was only written in part: write it again",
    "silent": "the description is fine, but the cartridge's sensor doesn't answer: look at its solder joints or its cable",
}


class ChipError(Exception):
    pass


class Port:
    """A serial port whose other end answers every line with one."""
    def __init__(self, path: str):
        try:
            import termios
            import tty
        except ImportError:
            raise ChipError("this step needs macOS or Linux") from None
        self.path, self.file, self.rest = path, os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK), b""
        try:
            tty.setraw(self.file, termios.TCSANOW)
            termios.tcflush(self.file, termios.TCIOFLUSH)
        except termios.error as problem:
            self.close()
            raise OSError(*problem.args) from None

    def close(self) -> None:
        os.close(self.file)

    def ask(self, line: str) -> str:
        os.write(self.file, f"{line}\n".encode())
        import select
        until = time.monotonic() + PATIENCE
        while b"\n" not in self.rest:
            if not select.select([self.file], [], [], max(until - time.monotonic(), 0))[0]:
                raise ChipError(f"{self.path}: no answer to '{line}'")
            some = os.read(self.file, 256)
            if not some:                                # ready, and nothing to read: the other end is gone
                raise ChipError(f"{self.path}: the keyboard isn't there any more")
            self.rest += some
        answer, self.rest = self.rest.split(b"\n", 1)
        text = answer.decode(errors="replace").strip()
        if text.startswith("error"):
            raise ChipError(f"{self.path}: {text}")
        return text


def half_of(port: Port) -> str:
    """Which half this is, or nothing if it is something else: ZMK has a second serial port, for ZMK Studio, which doesn't answer."""
    try:
        said = port.ask("?").split()
    except (ChipError, OSError):
        return ""
    return said[2] if said[:1] == ["cartridge"] and len(said) > 2 and said[2] in HALVES else ""


def find(half: str | None) -> Port:
    """The port of that half, or of the only one that is there. Both halves of a wireless keyboard can be on USB."""
    found, closed = {}, []
    for path in sorted(name for pattern in PORTS for name in glob(pattern)):
        try:
            port = Port(path)
        except OSError as problem:                      # another program has it, or this user may not use it
            closed.append(f"{path}: {problem.strerror}")
            continue
        side = half_of(port)
        if side and half in (None, side):
            found[path] = (side, port)
        else:
            port.close()
    if len(found) == 1:
        ((_, port),) = found.values()
        return port
    for _, port in found.values():
        port.close()
    if not found:
        raise ChipError("\n".join((f"no {half or 'keyboard'} answers on {' or '.join(PORTS)}", *closed)))
    raise ChipError(f"which one? {', '.join(f'{path} is an {side}' for path, (side, _) in found.items())}: add --half or --port")


def read(port: Port) -> bytes:
    def some(at: int, count: int) -> bytes:
        answer = port.ask(f"r {at:04x} {count:x}")
        if not re.fullmatch(f"{at:04x} [0-9a-f]{{{2 * count}}}", answer):
            raise ChipError(f"{port.path}: not what was asked for: '{answer}'")
        return bytes.fromhex(answer[5:])
    length = length_of(some(0, HEADER.size))
    return b"".join(some(at, min(PAGE, length - at)) for at in range(0, length, PAGE))


def write(port: Port, data: bytes) -> str:
    """The header goes in last: if anything stops this halfway, the checksum is wrong and the cartridge stays off."""
    for at in reversed(range(0, len(data), PAGE)):
        port.ask(f"w {at:04x} {data[at:at + PAGE].hex()}")
    if read(port) != data:
        raise ChipError("the chip doesn't hold what was written")
    return _running(port, data)


def _running(port: Port, data: bytes) -> str:
    wanted = f"running {len(data)} {data[7]:02x}{data[6]:02x}"
    until = time.monotonic() + STARTING
    while wanted not in (status := port.ask("?")):
        if time.monotonic() > until:
            raise ChipError(f"written, but the keyboard says '{status}'{_meaning(status)}")
        time.sleep(0.1)
    return status


def _meaning(status: str) -> str:
    """What the third word of a keyboard's answer to `?` means, if that needs saying."""
    says = MEANS.get(" ".join(status.split()[3:4]))
    return f"\n{says}" if says else ""


def _steps(args: argparse.Namespace) -> Iterator[str]:
    if args.step == "encode":
        data = cartridge.encode(cartridge.load(args.file))
        args.into.write_bytes(data)
        yield f"{args.into}: {len(data)} bytes"
        return
    data = cartridge.encode(cartridge.load(args.file)) if args.step == "write" else b""     # before the keyboard is asked for anything
    port = Port(args.port) if args.port else find(args.half)
    yield f"{port.path}: the {half_of(port) or 'port of something else'}"
    if args.step == "write":
        yield write(port, data)
    else:
        status = port.ask("?")
        yield f"{status}{_meaning(status)}"
        pprint(cartridge.decode(read(port)))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python3 -m tuple_kb.cartridge")
    steps = parser.add_subparsers(dest="step", required=True)
    encode = steps.add_parser("encode", help="turn a description into the bytes for the chip")
    encode.add_argument("file", type=Path)
    encode.add_argument("into", type=Path)
    for name, what in (("write", "write a description into the chip of the cartridge that is in the half on USB"),
                       ("read", "show what is in it")):
        step = steps.add_parser(name, help=what)
        if name == "write":
            step.add_argument("file", type=Path)
        step.add_argument("--half", choices=HALVES, help="which one, if both are on USB")
        step.add_argument("--port", help="its serial port; found by itself when left out")
    try:
        for line in _steps(parser.parse_args(argv)):
            print(line)
    except (ChipError, OSError, cartridge.DescriptionError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

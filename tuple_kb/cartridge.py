"""Puts a description into a cartridge's memory chip, over the USB cable of the keyboard it is in: docs/module-description.md

    python3 -m tuple_kb.cartridge write plugins/modules/knob_ec11/cartridge.toml

It needs nothing but Python, on macOS or Linux. The other end is build/firmware/cartridge/core/serial.c."""
import argparse
import os
import re
import select
import sys
import termios
import time
import tty
from collections.abc import Iterator
from glob import glob
from pathlib import Path
from pprint import pprint

from tuple_kb.core import cartridge
from tuple_kb.core.cartridge.binary import HEADER, length_of

PORTS = ("/dev/cu.usbmodem*", "/dev/ttyACM*")
PAGE = 32                                       # bytes the chip takes at once
PATIENCE = 1.0                                  # seconds, for an answer
STARTING = 2.0                                  # and for the cartridge to start with its new description


class ChipError(Exception):
    pass


class Port:
    """A serial port whose other end answers every line with one."""
    def __init__(self, path: str):
        self.path, self.file, self.rest = path, os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK), b""
        tty.setraw(self.file, termios.TCSANOW)
        termios.tcflush(self.file, termios.TCIOFLUSH)

    def close(self) -> None:
        os.close(self.file)

    def ask(self, line: str) -> str:
        os.write(self.file, f"{line}\n".encode())
        until = time.monotonic() + PATIENCE
        while b"\n" not in self.rest:
            if not select.select([self.file], [], [], max(until - time.monotonic(), 0))[0]:
                raise ChipError(f"{self.path}: no answer to '{line}'")
            self.rest += os.read(self.file, 256)
        answer, self.rest = self.rest.split(b"\n", 1)
        text = answer.decode(errors="replace").strip()
        if text.startswith("error"):
            raise ChipError(f"{self.path}: {text}")
        return text


def find() -> Port:
    """The keyboard's: ZMK has a second serial port, for ZMK Studio, and that one doesn't answer."""
    for path in sorted(name for pattern in PORTS for name in glob(pattern)):
        port = Port(path)
        try:
            if port.ask("?").startswith("cartridge "):
                return port
        except (ChipError, OSError):
            pass
        port.close()
    raise ChipError(f"no keyboard answers on {' or '.join(PORTS)}")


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
            raise ChipError(f"written, but the keyboard says '{status}'")
        time.sleep(0.1)
    return status


def _steps(args: argparse.Namespace) -> Iterator[str]:
    if args.step == "encode":
        data = cartridge.encode(cartridge.load(args.file))
        args.into.write_bytes(data)
        yield f"{args.into}: {len(data)} bytes"
        return
    data = cartridge.encode(cartridge.load(args.file)) if args.step == "write" else b""     # before the keyboard is asked for anything
    port = Port(args.port) if args.port else find()
    if args.step == "write":
        yield write(port, data)
    else:
        yield port.ask("?")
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

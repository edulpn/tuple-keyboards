"""python3 -m tuple_kb <step> [<keyboard>] [--build <name>] [--lhs <module>] [--rhs <module>]"""
import argparse
import sys
from collections.abc import Mapping
from itertools import product
from pathlib import Path

from tuple_kb import verify
from tuple_kb.build import firmware, order, parts_list
from tuple_kb.build.case import files as printed
from tuple_kb.core.keyboard import SIDES, Keyboard
from tuple_kb.core.plugin import Kind, Plugin
from tuple_kb.core.resolver import Design, ResolveError, resolve
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.render import boards, case, keymap

# One set of files for all builds. `more`: designs with the modules that go in the bays, but in none of the builds
SHARED = {"order": lambda designs, more, folder: order.files([*designs, *more], folder),
          "print": lambda designs, more, folder: printed.files([*designs, *more], folder),
          "parts": lambda designs, more, folder: parts_list.files(designs, more, folder),
          "render": lambda designs, more, folder: [*keymap.picture(designs[0], folder), *boards.pictures([*designs, *more], folder),
                                                   *case.pictures(designs, folder)]}


def on_either_half(keyboard: Keyboard, plugins: Mapping[str, Plugin]) -> list[Design]:
    """Each module on each half, in the first build that can take it."""
    designs = []
    for side, module in product(SIDES, (plugin.id for plugin in plugins.values() if plugin.kind is Kind.MODULE)):
        for build in keyboard.builds:
            try:
                designs.append(resolve(*keyboard.with_modules(build, {side: module}), plugins))
                break
            except ResolveError:
                continue
    return designs


def describe(design: Design) -> str:
    lines = [f"{design.keyboard.title}, build {design.build} ({design.firmware})"]
    for side, half in design.halves.items():
        lines += ["", f"{side}: " + ", ".join(p.id for p in half.plugins)]
        lines += [f"  {signal:<10} {pin.hole:<4} {pin.chip:<6} {', '.join(pin.users)}" for signal, pin in half.pins.items()]
        lines += [f"  {rail:<10} {use.used_ma:.0f} of {use.limit_ma:.0f} mA" for rail, use in half.rails.items()]
        closed = [name for name, is_closed in half.jumpers.items() if is_closed]
        lines += [f"  solder jumpers to close: {', '.join(closed) or 'none'}"]
    lines += ["", f"USB: {design.usb.used_ma:.0f} of {design.usb.limit_ma:.0f} mA",
              f"half board, the same for every build: {', '.join(design.board)}"]
    return "\n".join(lines)


def check(design: Design) -> tuple[str, bool]:
    """Every check of the design, as text, and whether all of them passed."""
    lines, passed = [f"{design.keyboard.title}, build {design.build}"], True
    for suite, checks in verify.SUITES.items():
        found = list(checks(design))
        lines += [f"  {'ok  ' if c.ok else 'FAIL'}  {suite}: {c.what}: {c.found}" for c in found]
        passed &= all(c.ok for c in found)
    return "\n".join(lines), passed


def main(argv: list[str] | None = None) -> int:
    keyboards = load_keyboards()
    parser = argparse.ArgumentParser(prog="python3 -m tuple_kb")
    steps = parser.add_subparsers(dest="step", required=True)
    for name, what in (("resolve", "work out a keyboard's builds and show what goes where"),
                       ("check", "run the simulations and checks on a keyboard's builds"),
                       ("order", "write the half board and its modules' boards, and the files to order them with"),
                       ("print", "write the case's parts for a 3D printer, each lying as it is printed"),
                       ("firmware", "write each build's QMK or ZMK source files"),
                       ("parts", "list what to buy for all its builds"),
                       ("render", "draw the pictures of the boards and the case")):
        step = steps.add_parser(name, help=what)
        step.add_argument("keyboard", nargs="?", choices=sorted(keyboards), help="all of them when left out")
        if name in (*SHARED, "firmware"):
            step.add_argument("--out", type=Path, default=Path("out"), help="folder to write to")
        step.add_argument("--build", help="only this one; all of them when left out")
        for side in SIDES:
            step.add_argument(f"--{side}", metavar="MODULE", help=f"the module on the {side}, in place of the build's own")
    args = parser.parse_args(argv)

    plugins, texts, failed = load_plugins(), [], False
    instead = {side: module for side in SIDES if (module := getattr(args, side))}
    if instead and not (args.keyboard and args.build):
        parser.error("--lhs and --rhs need a keyboard and its --build")
    chosen = [(keyboard, tuple(keyboard.builds)) for keyboard in ([keyboards[args.keyboard]] if args.keyboard else keyboards.values())]
    if args.build:
        if unknown := [keyboard.id for keyboard, builds in chosen if args.build not in builds]:
            parser.error(f"no build {args.build!r} of {', '.join(unknown)}: it has {', '.join(keyboards[unknown[0]].builds)}")
        chosen = [(added, (name,)) for added, name in (keyboard.with_modules(args.build, instead) for keyboard, _ in chosen)]
    if args.step in SHARED:
        for keyboard, builds in chosen:
            designs = [resolve(keyboard, build, plugins) for build in builds]
            folder = args.out / keyboard.id / (builds[0] if args.build else "shared")
            more = [] if args.build else on_either_half(keyboard, plugins)
            print(*SHARED[args.step](designs, more, folder), sep="\n")
        return 0
    for keyboard, builds in chosen:
        for build in builds:
            try:
                design = resolve(keyboard, build, plugins)
                if args.step == "firmware":
                    text, passed = "\n".join(map(str, firmware.files(design, args.out / keyboard.id / build / "firmware"))), True
                else:
                    text, passed = (describe(design), True) if args.step == "resolve" else check(design)
                texts.append(text)
                failed |= not passed
            except ResolveError as error:
                print(error, file=sys.stderr)
                failed = True
    print("\n\n".join(texts))
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())

"""python3 -m tuple_kb <step> [<keyboard>] [--build <name>]"""
import argparse
import sys
from pathlib import Path

from tuple_kb import verify
from tuple_kb.build import firmware, order, parts_list
from tuple_kb.build.case import files as printed
from tuple_kb.core.resolver import Design, ResolveError, resolve
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.render import boards, case

SHARED = {"order": order.files, "print": printed.files,            # what every build of a keyboard has in common
          "render": lambda design, folder: [*boards.pictures(design, folder), *case.pictures(design, folder)]}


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
        if name in (*SHARED, "parts", "firmware"):
            step.add_argument("--out", type=Path, default=Path("out"), help="folder to write to")
        if name not in (*SHARED, "parts"):
            step.add_argument("--build", help="only this one; all of them when left out")
    args = parser.parse_args(argv)

    plugins, texts, failed = load_plugins(), [], False
    if args.step in SHARED:                     # one board for every build, so any build's design will do
        for keyboard in [keyboards[args.keyboard]] if args.keyboard else keyboards.values():
            design = resolve(keyboard, next(iter(keyboard.builds)), plugins)
            print(*SHARED[args.step](design, args.out / keyboard.id / "shared"), sep="\n")
        return 0
    if args.step == "parts":
        for keyboard in [keyboards[args.keyboard]] if args.keyboard else keyboards.values():
            designs = [resolve(keyboard, build, plugins) for build in keyboard.builds]
            print(*parts_list.files(designs, args.out / keyboard.id / "shared"), sep="\n")
        return 0
    for keyboard in [keyboards[args.keyboard]] if args.keyboard else keyboards.values():
        for build in [args.build] if args.build else keyboard.builds:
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

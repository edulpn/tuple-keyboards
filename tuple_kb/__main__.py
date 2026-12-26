"""python3 -m tuple_kb <step> [<keyboard>] [--build <name>]"""
import argparse
import sys

from tuple_kb.core.resolver import Design, ResolveError, resolve
from tuple_kb.registry import load_keyboards, load_plugins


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


def main(argv: list[str] | None = None) -> int:
    keyboards = load_keyboards()
    parser = argparse.ArgumentParser(prog="python3 -m tuple_kb")
    steps = parser.add_subparsers(dest="step", required=True)
    step = steps.add_parser("resolve", help="check a keyboard's builds and show what goes where")
    step.add_argument("keyboard", nargs="?", choices=sorted(keyboards), help="all of them when left out")
    step.add_argument("--build", help="only this one; all of them when left out")
    args = parser.parse_args(argv)

    plugins, texts, failed = load_plugins(), [], False
    for keyboard in [keyboards[args.keyboard]] if args.keyboard else keyboards.values():
        for build in [args.build] if args.build else keyboard.builds:
            try:
                texts.append(describe(resolve(keyboard, build, plugins)))
            except ResolveError as error:
                print(error, file=sys.stderr)
                failed = True
    print("\n\n".join(texts))
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())

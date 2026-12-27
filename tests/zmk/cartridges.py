"""The two cartridges of the simulated bay, as C: python3 -m tests.zmk.cartridges > cartridges.h"""
from pathlib import Path

from tuple_kb.core import cartridge


def main() -> None:
    for name in ("pad", "sensor"):
        data = cartridge.encode(cartridge.load(Path(__file__).with_name(f"{name}.toml")))
        print(f"static const uint8_t {name}[] = {{{', '.join(map(str, data))}}};")


if __name__ == "__main__":
    main()

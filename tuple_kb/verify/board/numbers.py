"""The makers' numbers of the parts that are ordered: the value that is coded in each has to be the one that the design wants."""
import re
from collections.abc import Collection

from tuple_kb.core.check import Check
from tuple_kb.core.parts import Part

# by maker: where the digits are, and what they are counted in. The last one is how many zeros follow
CODED = {
    r"0805W8F(\d{3})(\d)T5E": 1.0,                          # UNI-ROYAL: 3300 is 330 ohm
    r"CL21\w(\d\d)(\d)\w{7}": 1e-12,                       # Samsung: 104 is 100 nF
    r"CC0805\w{5}\dBN(\d\d)(\d)": 1e-12,                   # YAGEO: 561 is 560 pF
    r"XC6206P(\d\d)()2MR(?:-G)?": 0.1,                      # Torex: 30 is 3.0 V
}


def coded(number: str) -> float | None:
    for pattern, unit in CODED.items():
        if found := re.fullmatch(pattern, number):
            return int(found[1]) * 10 ** int(found[2] or 0) * unit
    return None


def part_numbers(parts: Collection[Part]) -> Check:
    wrong = [f"{part.title}: {part.maker}" for part in parts if part.value and abs((coded(part.maker) or 0) / part.value - 1) > 0.01]
    numbers = {(part.lcsc, part.maker) for part in parts if part.lcsc}
    shared = {lcsc for lcsc, maker in numbers if any(lcsc == other and maker != its for other, its in numbers)}
    wrong += [f"{lcsc} for two different parts" for lcsc in shared]
    return Check("the makers' numbers are those of the values wanted", not wrong,
                 "; ".join(sorted(wrong)) or "resistors, capacitors, regulators")

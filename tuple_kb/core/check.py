"""The result of one check, the same whatever was checked."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Check:
    what: str
    ok: bool
    found: str              # the figure or the fault, in words: "3.41 V, at most 3.63 V"


def at_most(what: str, value: float, limit: float, unit: str, digits: int = 2) -> Check:
    return Check(what, value <= limit, f"{value:.{digits}f} {unit}, at most {limit:.{digits}f} {unit}")


def at_least(what: str, value: float, limit: float, unit: str, digits: int = 2) -> Check:
    return Check(what, value >= limit, f"{value:.{digits}f} {unit}, at least {limit:.{digits}f} {unit}")

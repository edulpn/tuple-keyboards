"""ngspice: a circuit written down element by element, and run over time."""
import os
import subprocess
import tempfile
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

GROUND = "0"
ARC_VOLTS = 15.0
Curve = Sequence[tuple[float, float]]       # points (x, y), x rising


class SpiceError(RuntimeError):
    pass


class Circuit:
    """Values are in SI units; a node is any name, "0" is the reference."""

    def __init__(self) -> None:
        self._lines: list[str] = []

    def _add(self, letter: str, text: str) -> None:
        self._lines.append(f"{letter}{len(self._lines)} {text}")

    def resistor(self, a: str, b: str, ohms: float) -> None:
        self._add("R", f"{a} {b} {ohms:.6g}")

    def capacitor(self, a: str, b: str, farads: float, volts: float = 0.0) -> None:
        self._add("C", f"{a} {b} {farads:.6g} IC={volts:.6g}")

    def inductor(self, a: str, b: str, henries: float) -> None:
        self._add("L", f"{a} {b} {henries:.6g} IC=0")

    def voltage(self, a: str, b: str, volts: float) -> None:
        self._add("V", f"{a} {b} {volts:.6g}")

    def waveform(self, a: str, b: str, points: Curve) -> None:
        """A voltage that follows (time, volts) points."""
        self._add("V", f"{a} {b} PWL({_flat(points)})")

    def element(self, a: str, b: str, amps_at_volts: Curve) -> None:
        """Anything whose current from a to b depends on the voltage across it: a diode from its datasheet's points."""
        self._add("B", f"{a} {b} I=pwl(v({a},{b}), {_flat(amps_at_volts, ', ')})")

    def current(self, a: str, b: str, expression: str) -> None:
        """A current from a to b given as an ngspice expression."""
        self._add("B", f"{a} {b} I={expression}")

    def contact(self, a: str, b: str, closed: tuple[float, float], ohms: float) -> None:
        """Touching between two times. A contact that opens while it carries amps draws an arc, which holds the
        voltage across it to about 15 V (gold; other contact metals less) until the current has gone."""
        start, end = closed
        edge, open_ = 20e-9, 1e-7
        self._add("B", f"{a} {b} I=v({a},{b})*pwl(time, 0, {open_}, {start:.6g}, {open_}, {start + edge:.6g}, {1 / ohms:.6g}, "
                       f"{end:.6g}, {1 / ohms:.6g}, {end + edge:.6g}, {open_}, {end + 1:.6g}, {open_})")
        self.element(a, b, ((-ARC_VOLTS - 10, -100), (-ARC_VOLTS, 0), (ARC_VOLTS, 0), (ARC_VOLTS + 10, 100)))

    def deck(self, probes: Sequence[str], stop: float, step: float, data: Path) -> str:
        return "\n".join(["* tuple", *self._lines, ".options method=gear reltol=2e-3 itl4=200", ".control", "set wr_singlescale",
                          f"tran {step:.6g} {stop:.6g} 0 {step:.6g} uic", f"wrdata {data} {' '.join(probes)}",
                          "quit", ".endc", ".end", ""])


def run(circuit: Circuit, probes: Sequence[str], stop: float, step: float) -> dict[str, np.ndarray]:
    """The circuit from time 0 to `stop`: the probes ("v(pin)", "v(a,b)") and "time", as arrays."""
    with tempfile.TemporaryDirectory() as folder:
        deck, data = Path(folder, "deck.cir"), Path(folder, "out")
        deck.write_text(circuit.deck(probes, stop, step, data))
        done = subprocess.run(["ngspice", "-b", deck], capture_output=True, text=True, timeout=120, check=False)
        found = next((p for p in (data, data.with_suffix(".data")) if p.exists()), None)
        if found is None:
            raise SpiceError(done.stdout[-1500:] + done.stderr[-1500:])
        table = np.array(found.read_text().split(), dtype=float).reshape(-1, len(probes) + 1)
    if table[-1, 0] < 0.999 * stop:         # ngspice writes what it has when it gives up part-way
        raise SpiceError(f"stopped at {table[-1, 0]:.3e} of {stop:.3e} s\n" + done.stdout[-1500:] + done.stderr[-1500:])
    return {"time": table[:, 0], **{probe: table[:, i + 1] for i, probe in enumerate(probes)}}


def run_all(jobs: Sequence[tuple[Circuit, Sequence[str], float, float]]) -> list[dict[str, np.ndarray]]:
    """Independent circuits side by side, one per core; results in the order given."""
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        return list(pool.map(lambda job: run(*job), jobs))


def _flat(points: Curve, between: str = " ") -> str:
    return between.join(f"{x:.6g}{between}{y:.6g}" for x, y in points)

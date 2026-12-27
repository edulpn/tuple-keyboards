"""What a module's description says, against its board: the lines, the knob's contacts and clicks, the button and the sensor."""
from collections.abc import Iterator, Mapping

from tuple_kb.core.carrier import OnBoard
from tuple_kb.core.cartridge import Description
from tuple_kb.core.plugin import Plugin
from tuple_kb.core.resolver import Design
from tuple_kb.core.signals import Signal

NAMES = {"GPIO1": Signal.GPIO1, "GPIO2": Signal.GPIO2, "SCLK": Signal.SCLK, "MOSI": Signal.MOSI, "MISO": Signal.MISO,
         "CS": Signal.MODULE_CS}
CLICK = {"EC11E15244G1": 2}                                     # changes of the contacts per detent, by the encoder's data sheet
SENSORS: Mapping[str, tuple[str, Mapping[str, Signal]]] = {     # the kind: its part, and where the firmware's code looks for its pins
    "pmw3610": ("pmw3610", {"SDIO": Signal.MISO, "SCLK": Signal.SCLK, "NCS": Signal.MODULE_CS, "NRESET": Signal.GPIO2,
                            "MOTION": Signal.GPIO1}),
    "iqs5xx": ("tps43", {"RDY": Signal.GPIO1, "NRST": Signal.GPIO2, "SCL": Signal.SCL, "SDA": Signal.SDA}),
}


def mistakes(design: Design) -> Iterator[str]:
    for module in {module.id: module for half in design.halves.values() for module in half.modules.values()}.values():
        found = _in(module) if module.cartridge else ["it has none"]
        yield from (f"{module.id}: {one}" for one in found)


def _in(module: Plugin) -> Iterator[str]:
    says, parts = module.cartridge, module.carrier.parts.values() if module.carrier else ()
    lines = {NAMES[line] for line in says.lines}
    if extra := lines - set(module.needs.signals):
        yield f"it uses {', '.join(sorted(extra))}, which its board doesn't"
    if says.button != module.needs.button:
        yield f"{'a' if says.button else 'no'} push button"
    held = {str(net) for one in parts if "resistor" in one.part.title and "3V3" in one.nets.values() for net in one.nets.values()} - {"3V3"}
    yield from _knobs(says, [one for one in parts if one.part.maker in CLICK], held)
    yield from _sensor(says, {one.part.id: one for one in parts})


def _knobs(says: Description, encoders: list[OnBoard], held: set[str]) -> Iterator[str]:
    wanted = [(str(one.nets["A"]), str(one.nets["B"]), CLICK[one.part.maker]) for one in encoders]
    found = [(*(str(NAMES[line]) for line in knob.lines), knob.steps) for knob in says.knobs]
    if [knob.pull_ups for knob in says.knobs] != [held >= {*one[:2]} for one in wanted]:
        yield f"its pull-ups are not those on its board, which hold {', '.join(sorted(held)) or 'nothing'}"
    if found != wanted:
        yield f"A, B and changes per click are {found}, the board has {wanted}"


def _sensor(says: Description, fitted: Mapping[str, OnBoard]) -> Iterator[str]:
    kinds = [kind for kind, (name, _) in SENSORS.items() if name in fitted]
    if kinds != ([says.sensor.kind] if says.sensor else []):
        yield f"its sensor is {says.sensor.kind if says.sensor else 'not there'}, the board has {', '.join(kinds) or 'none'}"
        return
    for name, pins in (SENSORS[kind] for kind in kinds):
        nets = {pad: str(fitted[name].nets[pad]) for pad in pins}
        if nets != {pad: str(signal) for pad, signal in pins.items()}:
            yield f"its sensor's pins are on {nets}"

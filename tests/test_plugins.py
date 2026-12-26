"""The standard checks every plugin gets by being in its folder, and the template with them."""
import importlib
import re
from pathlib import Path

import pytest
from shapely.geometry import Polygon

from tuple_kb.core import parts
from tuple_kb.core.plugin import Kind
from tuple_kb.core.signals import JUMPERED, SOCKET, Signal, bus_instances, can_carry, hole_for
from tuple_kb.registry import FOLDERS, load_plugins

ROOT = Path(__file__).parents[1]
PLUGINS = load_plugins()
TEMPLATE = importlib.import_module("plugins._template").PLUGIN
FOLDER = {p.id: ROOT / "plugins" / FOLDERS[p.kind] / p.id.replace("-", "_") for p in PLUGINS.values()}
FOLDER[TEMPLATE.id] = ROOT / "plugins" / "_template"
ALL = [*PLUGINS.values(), TEMPLATE]
CONTROLLERS = [p for p in ALL if p.kind == Kind.CONTROLLER]


@pytest.mark.parametrize("plugin", ALL, ids=lambda p: p.id)
class TestEveryPlugin:
    def test_has_a_page_with_its_title(self, plugin):
        page = FOLDER[plugin.id] / "README.md"
        assert page.is_file()
        assert page.read_text().splitlines()[0].lower() == f"# {plugin.title.lower()}"

    def test_names_firmwares_we_have(self, plugin):
        assert plugin.firmware and set(plugin.firmware) <= {"qmk", "zmk"}

    def test_uses_catalogue_parts(self, plugin):
        catalogue = [p for p in vars(parts).values() if isinstance(p, parts.Part)]
        assert all(p in catalogue for p in plugin.parts.values())

    def test_draws_no_negative_current(self, plugin):
        assert all(ma >= 0 for ma in (*plugin.needs.current_ma.values(), *plugin.needs.key_current_ma.values()))

    def test_has_legal_i2c_addresses(self, plugin):
        assert all(0x08 <= address <= 0x77 for address in plugin.needs.i2c)

    def test_gives_what_its_kind_has_to(self, plugin):
        given = {Kind.SWITCH: plugin.provides.pitch, Kind.MATRIX: plugin.provides.matrix, Kind.CONTROLLER: plugin.provides.pins}
        assert {kind for kind, value in given.items() if value} == given.keys() & {plugin.kind}

    def test_says_fast_only_of_signals_it_uses(self, plugin):
        assert set(plugin.needs.fast) <= set(plugin.needs.signals)

    def test_has_an_outline_if_it_is_a_module(self, plugin):
        assert bool(plugin.outline) == (plugin.kind == Kind.MODULE)
        assert not plugin.outline or Polygon(plugin.outline).is_valid


def test_the_template_is_not_offered():
    assert TEMPLATE.id not in PLUGINS


def test_part_ids_are_unique():
    ids = [p.id for p in {p for p in vars(parts).values() if isinstance(p, parts.Part)}]       # one part can have two uses, and names
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("controller", CONTROLLERS, ids=lambda p: p.id)
class TestEveryController:
    def test_runs_one_firmware(self, controller):
        assert len(controller.firmware) == 1

    def test_has_every_pro_micro_pin_and_no_hole_we_lack(self, controller):
        pins, holes = controller.provides.pins, {h for own, _ in SOCKET.values() for h in own}
        assert {h for h in holes if h.startswith("D")} <= set(pins) <= holes
        assert len({p.name for p in pins.values()}) == len(pins)

    @pytest.mark.parametrize("bus", ["i2c", "spi", "uart"])
    def test_has_each_bus_on_one_hardware_block(self, controller, bus):
        pins = controller.provides.pins
        roles = [bus_instances(pins[own[0]].functions, f) for own, f in SOCKET.values() if f.startswith(bus + ".")]
        assert roles and frozenset.intersection(*roles)


@pytest.mark.parametrize("controller, missing", [("rp2040-ce", []), ("nice-nano", ["led-data", "hand"])])
def test_the_signals_a_controller_cannot_carry(controller, missing):
    pins = PLUGINS[controller].provides.pins
    holes = {s: hole_for(s, pins) for s in SOCKET}
    assert [s for s, (_, f) in SOCKET.items() if not holes[s] or not can_carry(pins[holes[s]].functions, f)] == missing


def test_the_pin_table_on_the_controllers_page():
    """The page and the code say the same, hole by hole. A swapped pin anywhere shows up here."""
    page = re.sub(r"\[([^]]*)]\([^)]*\)", r"\1", (ROOT / "docs" / "controllers.md").read_text())        # links as plain text
    names = {"link TX": "LINK_TX", "link RX": "LINK_RX", "SDA": "SDA", "SCL": "SCL", "MISO": "MISO", "MOSI": "MOSI",
             "SCLK": "SCLK", "chip select": "MODULE_CS", "GPIO 1": "GPIO1", "GPIO 2": "GPIO2", "LED data": "LED_DATA",
             "which half": "HAND"}
    names |= {f"{line}{i}": f"{line}{i}" for line, count in (("ROW", 5), ("COL", 6)) for i in range(count)}
    rp2040, nrf52840, socket = {}, {}, {}
    for hole, gpio, port, use in re.findall(r"^\| ((?:D\d+|bottom \d)[^|]*) \| (GP\d+) \| ([^|]+) \| (.+) \|$", page, re.M):
        holes = [h.replace("bottom ", "B").replace("middle ", "M") for h in re.findall(r"D\d+|bottom \d|middle \d", hole)]
        rp2040[holes[0]] = gpio
        if port != "none":
            nrf52840[holes[-1]] = port
        socket[tuple(holes)] = {Signal[name] for words, name in names.items() if re.search(rf"\b{words}\b", use)}
    assert rp2040 == {hole: pin.name for hole, pin in PLUGINS["rp2040-ce"].provides.pins.items()}
    assert nrf52840 == {hole: pin.name for hole, pin in PLUGINS["nice-nano"].provides.pins.items()}
    expected = {holes: {s for s in Signal if SOCKET[s][0] == holes} for holes, _ in SOCKET.values()}
    expected["D8",] |= {s for s, hole in JUMPERED.items() if hole == "D8"}
    assert socket == expected


def test_the_slow_pins_of_the_nice_nano():
    """Written out from the nRF52840's pin table: these are for signals up to 10 kHz."""
    slow = {p.name for p in PLUGINS["nice-nano"].provides.pins.values() if "fast" not in p.functions}
    assert slow == {"P0.02", "P0.09", "P0.10", "P0.29", "P0.31", "P1.01", "P1.02", "P1.04", "P1.06", "P1.07", "P1.11",
                    "P1.13", "P1.15"}


def test_what_each_signal_asks_of_its_pin():
    asked = {}
    for signal, (_, function) in SOCKET.items():
        asked.setdefault(function, set()).add(signal)
    assert asked["fast"] == {Signal.LED_DATA}
    assert (asked["uart.tx"], asked["uart.rx"]) == ({Signal.LINK_TX}, {Signal.LINK_RX})
    assert asked["analog"] == {Signal.GPIO1, Signal.GPIO2}
    assert asked["digital"] == {s for s in Signal if s.name[:3] in ("ROW", "COL")} | {Signal.MODULE_CS, Signal.HAND}


def test_both_nfc_pins_of_the_nice_nano_are_rows():
    """Current leaks between them at different levels, and asleep the rows are all low and the columns all high."""
    pins = PLUGINS["nice-nano"].provides.pins
    on_nfc = {s for s in Signal if (hole := hole_for(s, pins)) and pins[hole].name in ("P0.09", "P0.10")}
    assert on_nfc == {Signal.ROW3, Signal.ROW4}


def test_rp2040_functions_match_the_datasheet():
    """A few rows of the RP2040 datasheet's GPIO function table, written out."""
    functions = importlib.import_module("plugins.controllers.rp2040_ce").functions
    for gpio, expected in {0: "spi0.miso uart0.tx i2c0.sda", 1: "spi0.cs uart0.rx i2c0.scl", 2: "spi0.sclk i2c1.sda",
                           3: "spi0.mosi i2c1.scl", 4: "spi0.miso uart1.tx i2c0.sda", 8: "spi1.miso uart1.tx i2c0.sda",
                           12: "spi1.miso uart0.tx i2c0.sda", 15: "spi1.mosi i2c1.scl", 19: "spi0.mosi i2c1.scl",
                           20: "spi0.miso uart1.tx i2c0.sda", 28: "spi1.miso uart0.tx i2c0.sda analog",
                           29: "spi1.cs uart0.rx i2c0.scl analog"}.items():
        assert functions(gpio) == {"digital", "fast", *expected.split()}, gpio

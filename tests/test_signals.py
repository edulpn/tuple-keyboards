from tuple_kb.core.signals import JUMPERED, SHARED, SOCKET, Signal, bus_instances, can_carry, hole_for


def test_every_signal_has_its_own_holes():
    holes = [hole for own, _ in SOCKET.values() for hole in own]
    assert set(SOCKET) == set(Signal)
    assert len(set(holes)) == len(holes) == 18 + 5 + 3      # the Pro Micro's, the bottom edge, the middle


def test_a_jumper_borrows_a_hole_of_another_signal():
    for signal, hole in JUMPERED.items():
        assert [s for s, (own, _) in SOCKET.items() if hole in own] not in ([], [signal])


def test_a_signal_is_met_at_its_own_hole_before_the_jumpered_one():
    assert hole_for(Signal.COL2, {"D8", "B1"}) == "B1"
    assert hole_for(Signal.COL2, {"D8", "M1"}) == "M1"
    assert hole_for(Signal.COL5, {"D8", "B4"}) == "B4"
    assert hole_for(Signal.COL5, {"D8"}) == "D8"
    assert hole_for(Signal.COL2, {"D8"}) is None


def test_only_buses_the_led_chain_and_the_rows_are_shared():
    on_a_bus = {s for s, (_, function) in SOCKET.items() if function.startswith(("i2c.", "spi."))}
    assert SHARED == on_a_bus | {Signal.LED_DATA} | {s for s in SOCKET if s.startswith("row")}


def test_can_carry():
    functions = {"digital", "spi0.miso", "uart1.tx"}
    assert can_carry(functions, "digital")
    assert can_carry(functions, "spi.miso")
    assert not can_carry(functions, "spi.mosi")
    assert not can_carry(functions, "analog")
    assert not can_carry((), "digital")


def test_bus_instances():
    assert bus_instances({"spi0.miso", "spi1.miso", "spi1.mosi", "digital"}, "spi.miso") == {"spi0", "spi1"}
    assert bus_instances({"digital"}, "spi.miso") == frozenset()

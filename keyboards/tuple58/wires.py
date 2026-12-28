"""Tuple58's copper that isn't part of the keys: around the controller, the link, the LED buffer and the module connector.

Laid by hand, in the lhs's frame. Each line starts on a face, and a change of face is a via.
"""
from tuple_kb.core.board import Wire

F, B = "F", "B"
FINE, SUPPLY, TRUNK = 0.2, 0.4, 0.6     # mm


def _port():
    """The port has its contacts on both faces, in opposite orders. Contacts 2 to 8 are joined on its left and 15 to 22 on its right,
    each pair round the ones nearer the middle, where the supplies are."""
    x, middle = 109.96, -31.2
    # on the right: along the upper half on face F, down on face B
    for n, net in enumerate(("row0", "row1", "gpio1", "mosi", "gpio2", "module-cs", "miso", "sclk")):
        pad, line, far = 1.75 + 0.5 * n, 1.6 + 0.6 * n, 113.0 + 0.6 * n
        yield Wire(net, FINE, (F, (x, middle + pad), (x + 0.75, middle + pad), (x + 2.0, middle + line), (far, middle + line),
                               B, (far, middle - line), (x + 2.0, middle - line), (x + 0.75, middle - pad), (x, middle - pad)))
    # on the left, along the upper half on face B: I2C and the LED data go down on face F
    for n, (net, lower) in enumerate((("LED-END", 1.62), ("scl", 2.2), ("sda", 2.7))):
        pad, upper, far = 1.75 + 0.5 * n, 1.8 + 0.6 * n, 107.45 - 0.6 * n
        yield Wire(net, FINE, (B, (x, middle + pad), (x - 0.75, middle + pad), (x - 1.5, middle + upper), (far, middle + upper),
                               F, (far, middle - lower), (x - 1.5, middle - lower), (x - 0.75, middle - pad), (x, middle - pad)))
    # and the rows and COL1 on face B, closer together, as their vias are below: past the ground via there, then to the right
    for n, (net, *turns) in enumerate((("row4", (105.65, -32.65), (107.5, -34.5), (107.9, -34.5)),
                                       ("row2", (105.25, -33.6), (106.8, -35.15), (107.2, -35.15)),
                                       ("row3", (104.85, -34.48), (106.17, -35.8), (106.5, -35.8)),
                                       ("col1", (104.45, -34.65), (105.9, -36.1), (105.9, -36.4)))):
        pad, upper = 3.25 + 0.5 * n, 3.6 + 0.42 * n
        yield Wire(net, FINE, (B, (x, middle + pad), (x - 0.75, middle + pad), (x - 2.3, middle + upper), (turns[0][0], middle + upper),
                               *turns, F, (x - 1.5, turns[-1][1]), (x - 0.75, middle - pad), (x, middle - pad)))
    # the middle: 3.3 V from the left, 5 V or the battery from the right, and ground
    yield Wire("3V3", 0.25, (F, (108.84, -29.95), (108.84, middle), B, (108.84, -29.95), (x, -29.95)))
    yield Wire("3V3", 0.25, (B, (108.84, middle), (108.84, -32.45), (x, -32.45)))
    yield Wire("3V3", 0.25, (F, (108.84, middle), (108.84, -32.45), (x, -32.45)))
    yield Wire("MODULE-RAW", 0.4, (B, (111.2, -24.0), (111.2, -27.0), (111.95, -27.75), (111.95, middle), F))
    for face in (F, B):
        yield Wire("MODULE-RAW", 0.3, (face, (111.95, middle), (110.96, middle)))
        for y in (middle - 0.25, middle + 0.25):
            yield Wire("MODULE-RAW", 0.28, (face, (110.96, middle), (110.7, y), (x, y)))
    for side in (-1, 1):
        yield Wire("GND", FINE, (F, (x, middle + side * 0.75), (110.95, middle + side * 0.75), (111.1, middle + side * 0.9),
                                 B, (110.95, middle + side * 0.75), (x, middle + side * 0.75)))


# from the grid to the inner thumb key: its column, its LED's data, its row (from the thumb row, then up to the pin) and 5 V
_INNER_THUMB_KEY = (
    Wire("col0", 0.25, (F, (138.95, -11.45), (147.73, -11.45), B, (147.73, -53.05), (146.2, -53.05), F, (106.7, -53.05), B,
                        (106.7, -61.2775))),
    Wire("LED-28", 0.25, (F, (105.3, -46.3188), (117.0, -46.3188), (118.2812, -47.6), (122.1, -47.6), B, (122.1, -67.6175),
                          (121.6, -68.1175), (117.075, -68.1175))),
    Wire("row4", 0.25, (F, (103.0038, -98.1473), (105.4772, -97.0974), (110.4969, -84.6732), (107.3, -73.1175), (122.7, -73.1175),
                        (124.0, -71.8175), (124.0, -54.0), (147.73, -54.0), (147.73, -15.11), (136.92, -15.11), B, (136.92, -5.7))),
    Wire("row4", 0.25, (F, (108.45, -72.0675), (108.45, -73.1175))),
    Wire("5V", 0.3, (B, (103.85, -73.1175), (115.3, -73.1175), (116.15, -72.2675), (116.15, -72.0675))),
)

# from the lower rows round the bay's opening, before it and up on its right: two rows on face B, two columns beside the row above on F
_ROUND_THE_OPENING = (
    Wire("row2", 0.25, (F, (105.3, -45.0188), (117.0, -45.0188), (118.2812, -46.3), (124.5, -46.3), B, (124.5, -52.4), (147.28, -52.4),
                        (147.28, -15.55), (139.6, -15.55), (139.6, 1.92), (136.92, 1.92))),
    Wire("row3", 0.25, (F, (105.3, -64.0688), (105.3, -51.7), (130.0, -51.7), B, (146.83, -51.7), (146.83, -16.2), (138.3, -16.2),
                        (138.3, -3.16), (136.92, -3.16))),
    Wire("col4", 0.25, (F, (105.3, -45.6688), (117.0, -45.6688), (118.2812, -46.95), (146.83, -46.95), (146.83, -16.37), (130.17, -16.37),
                        (129.3, -15.5), B, (129.3, -5.7))),
    Wire("col5", 0.25, (F, (105.3, -64.7188), (105.9, -64.7188), (105.9, -52.4), (147.28, -52.4), (147.28, -15.74), (131.84, -15.74),
                        B, (131.84, -5.7))),
)

WIRES = (
    *_port(),
    *_INNER_THUMB_KEY,
    *_ROUND_THE_OPENING,
    # module signals: from the controller's left side straight down to the right of the port
    Wire("gpio1", FINE, (F, (136.92, 9.54), (135.65, 8.27), (120.4, 8.27), B, (114.2, 8.27), (114.2, -28.4))),
    Wire("gpio2", FINE, (F, (136.92, 7.0), (135.65, 5.73), (120.4, 5.73), B, (115.4, 5.73), (115.4, -27.2))),
    Wire("module-cs", FINE, (B, (121.68, 4.46), (116.0, 4.46), (116.0, -26.6))),
    Wire("sclk", FINE, (B, (121.68, 1.92), (116.45, 1.92), (116.45, -10.6), (117.2, -11.35), (117.2, -25.4))),
    Wire("miso", FINE, (B, (121.68, 7.0), (114.8, 7.0), (114.8, -12.75), F, (116.6, -12.75), B, (116.6, -26.0))),
    Wire("mosi", FINE, (B, (121.68, -0.62), (116.9, -0.62), (116.9, -10.2), (117.8, -11.1), (117.8, -13.55),
                       F, (114.8, -13.55), B, (114.8, -27.8))),
    # down to its left on face F: I2C, the LED data, 3.3 V and the first two rows
    Wire("sda", FINE, (B, (121.68, 12.08), (106.9, 12.08), (106.9, -17.4), F, (106.75, -17.55), (106.75, -27.7), (106.25, -28.2))),
    Wire("scl", FINE, (B, (121.68, 9.54), (119.77, 11.45), (107.5, 11.45), (107.5, -16.6), F, (107.5, -18.2), (107.15, -18.55),
                       (107.15, -28.5), (106.85, -28.8))),
    Wire("LED-END", FINE, (B, (109.75, 8.65), (108.95, 7.85), (108.95, -16.5), (109.05, -16.6), (109.05, -17.0), F,
                           (109.05, -17.6), (107.55, -19.1), (107.55, -29.3), (107.45, -29.4))),
    Wire("3V3", SUPPLY, (B, (136.92, 14.62), (135.65, 13.35), (109.1, 13.35), (108.7, 12.95), F, (108.7, 10.8), B, (108.35, 10.45),
                         (108.35, -20.2), F)),
    Wire("3V3", 0.3, (F, (108.35, -20.2), (108.1, -20.45), (108.1, -29.7), (108.35, -29.95), (109.96, -29.95))),
    Wire("row0", FINE, (F, (109.75, -10.8), B, (109.75, -20.75), (109.2, -21.3), F, (108.55, -21.95), (108.55, -29.3), (108.7, -29.45),
                        (109.96, -29.45))),
    Wire("row1", FINE, (F, (110.4, -14.48), B, (110.4, -22.4), F, (108.95, -23.85), (108.95, -28.8), (109.1, -28.95), (109.96, -28.95))),
    # up to its left on face B: COL1 from above, the other rows, and the last LED's data
    Wire("col1", FINE, (F, (105.3, -12.1), B, (105.3, -26.34))),
    Wire("row2", FINE, (F, (107.2, -45.0188), B, (107.2, -35.15))),
    Wire("row3", FINE, (F, (106.6, -51.7), B, (106.5, -51.6), (106.5, -35.8))),
    Wire("row4", FINE, (F, (124.0, -54.0), (107.9, -54.0), B, (107.9, -34.5))),
    Wire("LED-END", FINE, (B, (111.975, -70.87), (106.08, -70.87), (105.58, -70.37), (105.58, -50.0), F, (108.6, -50.0), B, (108.6, -33.15),
                           (108.2, -32.8), F)),
    # the LEDs' data: controller, buffer, resistor, first LED; the last one's to the connector and the bypass
    Wire("led-data", 0.25, (F, (121.68, -3.16), (114.0, -3.16), (114.0, 9.3), (113.55, 9.8), (111.05, 9.8))),
    Wire("led-data", 0.25, (F, (114.0, 5.6), (110.05, 5.6))),
    Wire("led-data", 0.25, (F, (110.05, 5.6), (111.4, 5.6), B, (112.75, 5.6))),
    Wire("led-data", 0.25, (F, (111.05, 9.8), (111.05, 8.65), B, (111.05, 9.8), (113.55, 9.8))),
    Wire("5V", SUPPLY, (B, (103.85, 9.65), (105.1, 9.65))),
    Wire("5V", SUPPLY, (F, (105.1, 9.65), (108.3, 9.65), (108.6, 9.35), (108.6, 7.9), (108.9, 7.6), (110.05, 7.6),
                        (112.45, 7.6), (112.75, 7.3), (112.75, 6.55))),
    Wire("5V", SUPPLY, (F, (110.05, 7.6), B, (110.05, 6.55))),
    Wire("LED-BUFFERED", 0.25, (B, (110.05, 4.65), (110.05, 2.6), (110.4, 1.6))),
    Wire("LED-BUFFERED", 0.25, (F, (112.75, 4.65), (112.75, 3.5), (110.4, 3.5), (110.4, 1.6))),
    Wire("LED-0", 0.25, (F, (112.4, 1.6), (112.4, -0.22), (103.05, -0.22), B, (103.05, -1.42), (102.55, -1.92), (98.025, -1.92))),
    Wire("LED-END", FINE, (B, (109.75, 9.8), (109.75, 8.65), F, (109.75, 9.8))),
    # and to the jumper that gives the port D1 for it
    Wire("LED-END", FINE, (F, (109.75, 9.8), (109.75, 13.65), (109.0, 14.4), (106.75, 14.4), (106.15, 15.0), (106.15, 15.1),
                           B, (106.15, 16.4))),
    Wire("LED-END", FINE, (F, (106.15, 15.1), (106.15, 16.4))),
    Wire("link-tx", FINE, (F, (121.68, 22.24), (117.24, 17.8), B, (108.6, 17.8), (107.45, 16.65), (107.45, 15.1), F, (107.45, 16.4))),
    # ground, where the pour doesn't reach a pad
    Wire("GND", 0.25, (F, (110.05, 4.65), (111.4, 4.4), B, (112.75, 4.65))),
    # and from face to face where wires or the bay's opening cut it off: left of the opening twice, and at the jumper behind it
    Wire("GND", 0.25, (F, (112.0, -20.5), B)),
    Wire("GND", 0.25, (F, (112.5, -40.5), B)),
    Wire("GND", 0.25, (F, (135.05, -13.4), (135.65, -12.8), (135.65, -12.3), B)),
    # columns: the nRF52840's middle holes beside the RP2040's bottom ones, and the jumper for the sixth
    *(Wire(f"col{2 + n}", 0.25, (B, (124.22 + 2.54 * n, -5.7), (124.76 + 2.54 * n, -2.605), (124.22 + 2.54 * n, -0.62))) for n in range(3)),
    Wire("col5", 0.25, (F, (131.84, -5.7), (131.84, 3.19), (115.9, 3.19), (115.9, 9.8), B, (114.85, 9.8))),
    Wire("col5", 0.25, (F, (115.9, 9.8), (114.85, 9.8))),
    Wire("hand", 0.25, (B, (134.38, -5.7), (134.38, -11.0), (133.75, -11.63), (133.75, -12.3), F, (133.75, -13.4))),
    Wire("hand", 0.25, (B, (133.75, -12.3), (133.75, -13.4))),
    # battery and RAW, then 5 V: from its jumper along the back to the LEDs
    Wire("BATTERY", TRUNK, (B, (112.4, 25.6), (112.4, 22.3))),
    Wire("BATTERY", TRUNK, (F, (112.4, 22.3), (112.4, 18.6), (110.4, 16.6), (110.4, 16.5))),
    Wire("BATTERY", TRUNK, (F, (112.4, 18.6), (114.4, 16.6), (114.4, 16.5))),
    Wire("RAW", TRUNK, (F, (109.9, 25.6), (109.9, 22.3))),
    Wire("RAW", SUPPLY, (F, (109.9, 25.6), (109.06, 24.76), (106.2, 24.76))),
    Wire("MODULE-RAW", SUPPLY, (F, (106.2, 21.64), (108.1, 21.64), (109.2, 20.54), (109.2, 15.4), B, (109.2, 15.1), (106.2, 12.1),
                               (106.2, -19.4), (110.8, -24.0), (111.2, -24.0))),              # to the port
    Wire("RAW", TRUNK, (F, (109.9, 23.95), (136.0, 23.95), (136.92, 23.03), (136.92, 22.24))),
    Wire("RAW", TRUNK, (F, (136.0, 23.95), (140.6, 23.95), (141.45, 24.8), (141.95, 24.8))),
    Wire("RAW", TRUNK, (F, (140.6, 23.95), B, (141.45, 24.8), (141.95, 24.8))),
    Wire("5V", 0.5, (B, (143.25, 24.8), (143.25, 23.2), (141.02, 20.97), (117.4, 20.97), (116.43, 20.0), (105.6, 20.0), (103.85, 18.25),
                     (103.85, 10.88))),
    Wire("5V", TRUNK, (B, (143.25, 23.2), (145.375, 23.2))),
    Wire("5V", TRUNK, (F, (143.25, 24.8), (143.25, 23.2), (145.375, 23.2))),
    # the link: jack, fuse, resistors and capacitors
    Wire("LINK-5V", TRUNK, (F, (146.7, 11.475), (149.54, 11.475), (149.54, 21.0), (149.825, 23.2))),
    Wire("LINK-5V", TRUNK, (F, (146.7, 15.725), (149.54, 15.725))),
    Wire("LINK-D+", 0.2, (F, (148.05, 14.025), (146.7, 13.175), (146.2, 13.175), (145.6, 13.775), (145.6, 14.45), (145.15, 14.9))),
    Wire("LINK-D-", 0.2, (B, (148.05, 13.175), (146.7, 14.025), (146.2, 14.025), (145.6, 13.425), (145.6, 11.35), (145.15, 10.9))),
    # and what leads static on its data lines to ground
    Wire("LINK-D+", 0.2, (F, (145.6, 13.775), (144.9, 13.075), (143.7, 13.075), (143.4, 12.775), (143.4, 5.0), (145.1, 3.3),
                          (147.15, 3.3))),
    Wire("LINK-D-", 0.2, (B, (145.15, 10.9), (146.1, 9.95), (146.1, 7.95), (147.15, 6.9), (147.45, 6.9))),
    Wire("link-tx", 0.25, (F, (121.68, 22.24), (122.95, 20.97), (138.88, 20.97), (141.65, 18.2), (141.65, 14.9))),
    Wire("link-rx", 0.25, (F, (121.68, 19.7), (122.95, 18.43), (138.43, 18.43), (139.5, 17.36), (139.5, 11.9), (140.5, 10.9),
                           (141.65, 10.9), (141.65, 6.7))),
    Wire("RST", 0.25, (F, (136.92, 17.16), (138.5, 15.58), (138.5, 2.9), (144.15, -2.75), (150.65, -2.75))),
)

"""Tuple58's copper that isn't part of the keys: around the controller, the link, the LED buffer and the module connector.

Laid by hand, in the lhs's frame. Each line starts on a face, and a change of face is a via.
"""
from tuple_kb.core.board import Wire

F, B = "F", "B"
FINE, SUPPLY, TRUNK = 0.2, 0.4, 0.6     # mm


def _module_connector():
    """The connector has its contacts on both faces, in opposite orders. The contacts of one end are joined on its left,
    those of the other end on its right, each pair round the ones further in."""
    x, middle, pitch, spread = 109.96, -18.0, 0.5, 0.6
    left = {5: ("5V", 108.7), 4: ("LED-END", 108.1), 3: ("scl", 107.5), 2: ("sda", 106.9), 0: ("3V3", 106.3)}
    right = {6: ("gpio1", 114.2), 7: ("mosi", 114.8), 8: ("gpio2", 115.4), 9: ("module-cs", 116.0),
             10: ("miso", 116.6), 11: ("sclk", 117.2)}
    for contacts, side, here, there in ((left, -1, B, F), (right, 1, F, B)):
        for number, (net, far) in contacts.items():
            step = abs(number - 5.5)
            pad = step * pitch                              # above the middle on the face `here`, below it on the other
            line = step * spread if step > 0.5 else pad
            near, out = x + side * 0.65, x + (1.7 if side > 0 else -1.26)
            yield Wire(net, FINE, (here, (near, middle + pad), (out, middle + line), (far, middle + line),
                                   there, (far, middle - line), (out, middle - line), (near, middle - pad)))


# from the grid to the inner thumb key: its column, its LED's data, its row (from the thumb row, then up to the pin) and 5 V
_INNER_THUMB_KEY = (
    Wire("col0", 0.25, (F, (119.8, -11.45), B, (119.8, -53.2), (106.7, -53.2), (106.7, -61.2775))),
    Wire("LED-28", 0.25, (F, (105.3, -46.3188), (122.1, -46.3188), B, (122.1, -67.6175), (121.6, -68.1175), (117.075, -68.1175))),
    Wire("row4", 0.25, (F, (103.0038, -98.1473), (105.4772, -97.0974), (110.4969, -84.6732), (107.3, -73.1175), (122.7, -73.1175),
                        (124.0, -71.8175), (124.0, -54.0), (136.92, -54.0), B, (136.92, -5.7))),
    Wire("row4", 0.25, (F, (108.45, -72.0675), (108.45, -73.1175))),
    Wire("5V", 0.3, (B, (103.85, -73.1175), (115.3, -73.1175), (116.15, -72.2675), (116.15, -72.0675))),
)

WIRES = (
    *_module_connector(),
    *_INNER_THUMB_KEY,
    # module signals: from the controller's left side straight down to the connector's right
    Wire("gpio1", FINE, (F, (136.92, 9.54), (135.65, 8.27), (120.4, 8.27), B, (114.2, 8.27), (114.2, -17.75))),
    Wire("gpio2", FINE, (F, (136.92, 7.0), (135.65, 5.73), (120.4, 5.73), B, (115.4, 5.73), (115.4, -16.5))),
    Wire("module-cs", FINE, (B, (121.68, 4.46), (116.0, 4.46), (116.0, -15.9))),
    Wire("sclk", FINE, (B, (121.68, 1.92), (116.45, 1.92), (116.45, -10.6), (117.2, -11.35), (117.2, -14.7))),
    Wire("miso", FINE, (B, (121.68, 7.0), (114.8, 7.0), (114.8, -12.75), F, (116.6, -12.75), B, (116.6, -15.3))),
    Wire("mosi", FINE, (B, (121.68, -0.62), (116.9, -0.62), (116.9, -10.2), (117.8, -11.1), (117.8, -13.55),
                       F, (114.8, -13.55), B, (114.8, -17.1))),
    # I2C, 3.3 V and 5 V to its left
    Wire("sda", FINE, (B, (121.68, 12.08), (106.9, 12.08), (106.9, -13.9), F, (106.9, -15.9))),
    Wire("scl", FINE, (B, (121.68, 9.54), (119.77, 11.45), (107.5, 11.45), (107.5, -13.2), F, (107.5, -16.5))),
    Wire("3V3", SUPPLY, (B, (136.92, 14.62), (135.65, 13.35), (106.3, 13.35), (106.3, -13.2), F)),
    Wire("3V3", FINE, (F, (106.3, -13.2), (106.3, -14.7))),
    Wire("5V", FINE, (B, (103.85, -17.75), (108.7, -17.75))),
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
    Wire("LED-END", FINE, (B, (108.1, -17.1), (105.58, -17.1), F, (105.58, -24.6), B, (105.58, -70.37), (106.08, -70.87),
                          (111.975, -70.87))),
    Wire("LED-END", FINE, (F, (108.1, -17.1), (108.1, -13.9), B, (108.1, 9.8), (109.75, 9.8))),
    Wire("LED-END", FINE, (B, (109.75, 9.8), (109.75, 8.65), F, (109.75, 9.8))),
    # ground, where the pour doesn't reach a pad
    Wire("GND", FINE, (B, (109.96, -15.75), (112.2, -15.75))),
    Wire("GND", FINE, (F, (109.96, -20.25), (112.2, -20.25))),
    Wire("GND", 0.25, (F, (110.05, 4.65), (111.4, 4.4), B, (112.75, 4.65))),
    # columns: the nRF52840's middle holes beside the RP2040's bottom ones, and the jumper for the sixth
    *(Wire(f"col{2 + n}", 0.25, (B, (124.22 + 2.54 * n, -5.7), (124.76 + 2.54 * n, -2.605), (124.22 + 2.54 * n, -0.62))) for n in range(3)),
    Wire("col5", 0.25, (F, (131.84, -5.7), (131.84, 3.19), (115.9, 3.19), (115.9, 9.8), B, (114.85, 9.8))),
    Wire("col5", 0.25, (F, (115.9, 9.8), (114.85, 9.8))),
    Wire("hand", 0.25, (B, (134.38, -5.7), (134.38, -11.0), (133.75, -11.63), (133.75, -13.4), (133.75, -14.8), F, (133.75, -13.4))),
    # the module's button
    Wire("col1", 0.25, (F, (109.4, -32.77), (121.68, -32.77), B, (121.68, -12.2188))),
    Wire("SW41", 0.25, (F, (109.4, -30.23), (112.75, -30.23))),
    Wire("row4", 0.25, (F, (116.05, -30.23), (136.92, -30.23), B, (136.92, -28.0))),
    # battery and RAW, then 5 V: from its jumper along the back to the LEDs
    Wire("BATTERY", TRUNK, (B, (112.4, 25.6), (112.4, 22.3))),
    Wire("BATTERY", TRUNK, (F, (112.4, 22.3), (112.4, 18.6), (110.4, 16.6), (110.4, 16.5))),
    Wire("BATTERY", TRUNK, (F, (112.4, 18.6), (114.4, 16.6), (114.4, 16.5))),
    Wire("RAW", TRUNK, (F, (109.9, 25.6), (109.9, 22.3))),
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
    Wire("link-tx", 0.25, (F, (121.68, 22.24), (122.95, 20.97), (138.88, 20.97), (141.65, 18.2), (141.65, 14.9))),
    Wire("link-rx", 0.25, (F, (121.68, 19.7), (122.95, 18.43), (138.43, 18.43), (139.5, 17.36), (139.5, 11.9), (140.5, 10.9),
                           (141.65, 10.9), (141.65, 6.7))),
    Wire("RST", 0.25, (F, (136.92, 17.16), (138.5, 15.58), (138.5, 2.9), (144.15, -2.75), (150.65, -2.75))),
)

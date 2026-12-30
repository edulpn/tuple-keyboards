"""Component values and electrical limits that more than one part of the platform needs, and where each comes from.

The half board is built with them, the parts list orders them and the simulations test them. A pair is (lowest, highest).
"""

# ---------------------------------------------------------------- what we choose
LINK_OHMS = 680.0                           # in series with each data line of the link, on each half
LINK_CAPACITOR = 560e-12                     # from each of the link's pins to ground
LINK_FARADS = (0.8 * LINK_CAPACITOR, 1.2 * LINK_CAPACITOR)
LINK_SURGE_FARADS = 5e-12                   # of the surge diode at each data contact of the jack, at most
LINK_BAUD = 115_200                         # half of QMK's default, which these resistors would round off too much
STRAP_OHMS = 1000.0                        # that hold a line of the port low or high, to say which module it is
ONE_LINE_OHMS = 4700.0                      # from MOSI to the one data line of a sensor that has no two
ONE_LINE_HZ = 500_000                       # its clock, with that resistor. The trackball's sensor takes up to 2 MHz
LED_DATA_OHMS = 330.0                       # between the LED buffer and the first LED
LED_CAPACITOR = 100e-9                      # beside each LED

# ---------------------------------------------------------------- 5 V, from the computer to the far LED
USB_VOLTS = (4.75, 5.5)                     # at the computer: USB 2.0's lowest, USB-C's highest
USB_DATA_HIGHEST = 3.6                      # what a computer puts on a data line (USB 2.0, 7.1.7.3)
USB_DATA_OHMS = 28.0                        # a computer's data line, driven: 28 to 44 ohm at full speed (USB 2.0, 7.1.1)
USB_CABLE_OHMS = (0.1, 0.5)                 # both ways. USB 2.0 allows 125 mV each way at 0.5 A
CONTROLLER_FUSE_OHMS = (0.1, 0.7)           # between its USB port and RAW: a resettable 0.5 A fuse, after a trip at worst
CONTROLLER_DIODE_VOLTS = (0.0, 0.45)        # and there too: some boards have a Schottky diode (Frood, Helios), some none.
                                            # The Helios' PMEG2010BELD: 0.49 V at most at 1 A and 25 C; here it carries 0.3 A
REGULATOR_AMPS = (0.05, 0.6)                # into a 3.3 V line that is still empty. The AP2112 folds back to 0.05 A
FUSE_OHMS = (0.11, 0.45)                    # MF-MSMF075 (Bourns), one on each half; an hour after a trip at worst
BATTERY_OHMS = 0.1                          # both ways: battery socket to controller, the switch's contacts left out. 20 mV at 200 mA
LINK_CABLE_OHMS = (0.05, 0.35)              # both ways, contacts included. USB-C: 500 mV on 5 V and 250 mV on ground at 3 A
BOARD_OHMS = 0.1, 0.2                       # both ways: controller to link jack, link jack to the last LED. The board check's limits

# ---------------------------------------------------------------- the link's cable, up to 2 m of USB-C
LINK_CABLE_HENRIES = 1.4e-6                 # 5 V and ground together
LINK_CABLE_FARADS = 200e-12

# ---------------------------------------------------------------- RP2040 (datasheet 5.5.2 and 5.5.3), at 3.3 V
PIN_LOWEST = -0.5
PIN_ABOVE_SUPPLY = 0.5                      # over the chip's own 3.3 V, whatever that is at the moment
PIN_UNPOWERED = 3.63                        # with the chip's 3.3 V at zero, up to here next to no current flows in
PIN_AMPS = 4e-3                             # through one pin, its drive strength as delivered
PINS_AMPS = 50e-3                           # out of all pins together
PIN_READS_LOW, PIN_READS_HIGH = 0.8, 2.0
PIN_DRIVE_OHMS = (30.0, 170.0)              # an output. The highest is the datasheet's 2.62 V at 4 mA
PIN_PULL_UP_OHMS = 80e3
PIN_FARADS = 5e-12
LOGIC_VOLTS = (3.2, 3.4)                    # what the controllers' 3.3 V regulators give

NRF_READS = 0.3, 0.7                        # the nRF52840's, of its supply (product specification 6.9.2)
PULL_OHMS = 11e3, 80e3                      # a controller's own pull-ups and pull-downs: the nRF52840's 11 to 16, the RP2040's 50 to 80

# ---------------------------------------------------------------- PMW3610, the trackball's sensor (PixArt, r2.4), of its supply
SENSOR_VOLTS = (1.7, 3.3)                   # for its inputs and outputs, ripple included
SENSOR_IO_VOLTS = 3.0                       # what it gets: the XC6206P302MR's, which is within 2 %
SENSOR_SUPPLY = (0.98 * SENSOR_IO_VOLTS, 1.02 * SENSOR_IO_VOLTS)
SENSOR_INPUT_ABOVE = 0.5                    # V over its supply: no input may be higher
SENSOR_READS_LOW, SENSOR_READS_HIGH = 0.2, 0.8
SENSOR_DRIVES = 0.2                         # how far it stays off its supply or ground with 1 mA through its data pin
SENSOR_SETUP = 120e-9                       # s: its data has to be there this long before the clock rises
SENSOR_LATE = 120e-9 + 200e-9               # s: and its answer comes this long after the clock falls, its edge included
MODULE_LINE_FARADS = 60e-12                 # the sensor's pin, the controller's two, 50 mm of cable and 210 mm of track

# ---------------------------------------------------------------- SN74LV1T34, the LED buffer (TI SCLS743)
BUFFER_VOLTS = (1.6, 5.5)
BUFFER_READS_LOW, BUFFER_READS_HIGH = 0.8, 2.1      # from a 4.5 to 5.5 V supply
BUFFER_DRIVE_OHMS = (20.0, 90.0)            # the highest: 3.95 V at 8 mA from 4.5 V is 69 ohm

# ---------------------------------------------------------------- SK6812 MINI-E, the LEDs (rev. 02)
LED_LOWEST_VOLTS = 3.7
MODULE_MA_BESIDE_LEDS = 8.0                 # a module that draws more dims them. With this much on both halves there is just enough
LED_READS_LOW, LED_READS_HIGH = 0.3, 0.7    # of its supply
LED_FARADS = 15e-12
LED_BIT = 1.25e-6                           # s, and for how long it is high: what QMK sends and what the LED accepts
LED_HIGH = {0: 0.35e-6, 1: 0.90e-6}
LED_ACCEPTS = {0: (0.25e-6, 0.4e-6), 1: (0.7e-6, 1.0e-6)}      # older sheets allow more

"""Component values and electrical limits that more than one part of the platform needs, and where each comes from.

The half board is built with them, the parts list orders them and the simulations test them. A pair is (lowest, highest).
"""

# ---------------------------------------------------------------- what we choose
LINK_OHMS = 100.0                           # in series with each data line of the link, on each half
LINK_FARADS = (0.8e-9, 1.2e-9)              # from the link's receiving pin to ground, on each half: 1 nF
LINK_BAUD = 230_400                         # QMK's default for a full-duplex split link
LED_DATA_OHMS = 330.0                       # between the LED buffer and the first LED

# ---------------------------------------------------------------- 5 V, from the computer to the far LED
USB_VOLTS = (4.75, 5.5)                     # at the computer: USB 2.0's lowest, USB-C's highest
USB_DATA_HIGHEST = 3.6                      # what a computer puts on a data line (USB 2.0, 7.1.7.3)
USB_CABLE_OHMS = (0.1, 0.5)                 # both ways. USB 2.0 allows 125 mV each way at 0.5 A
CONTROLLER_FUSE_OHMS = (0.1, 0.7)           # between its USB port and RAW: a resettable 0.5 A fuse, after a trip at worst
FUSE_OHMS = (0.18, 0.60)                    # MF-R075 (Bourns MF-R), one on each half; an hour after a trip at worst
LINK_CABLE_OHMS = (0.05, 0.35)              # both ways. USB-C allows 250 mV each way at 3 A, contacts included
BOARD_OHMS = 0.2                            # both ways, from the link jack to the last LED: the limit the board check holds

# ---------------------------------------------------------------- the link's cable, up to 2 m of USB-C
LINK_CABLE_HENRIES = 1.4e-6                 # 5 V and ground together
LINK_CABLE_FARADS = 200e-12

# ---------------------------------------------------------------- RP2040 (datasheet 5.5.3), at 3.3 V
PIN_VOLTS = (-0.5, 3.63)                    # what an unpowered pin takes; a powered one takes 3.8 V
PIN_READS_LOW, PIN_READS_HIGH = 0.8, 2.0
PIN_DRIVE_OHMS = (30.0, 170.0)              # an output. The highest is the datasheet's 2.62 V at 4 mA
PIN_PULL_UP_OHMS = 80e3
PIN_FARADS = 5e-12
LOGIC_VOLTS = (3.2, 3.4)                    # what the controllers' 3.3 V regulators give

# ---------------------------------------------------------------- SN74LV1T34, the LED buffer (TI SCLS743)
BUFFER_VOLTS = (1.6, 5.5)
BUFFER_READS_LOW, BUFFER_READS_HIGH = 0.8, 2.1      # from a 4.5 to 5.5 V supply
BUFFER_DRIVE_OHMS = (20.0, 90.0)            # the highest: 3.8 V at 8 mA from 4.5 V

# ---------------------------------------------------------------- SK6812 MINI-E, the LEDs (rev. 02)
LED_LOWEST_VOLTS = 3.7
LED_READS_LOW, LED_READS_HIGH = 0.3, 0.7    # of its supply
LED_FARADS = 15e-12
LED_BIT = 1.25e-6                           # s, and for how long it is high: what QMK sends and what the LED accepts
LED_HIGH = {0: 0.35e-6, 1: 0.90e-6}
LED_ACCEPTS = {0: (0.2e-6, 0.4e-6), 1: (0.58e-6, 1.0e-6)}

"""The case's sizes, in mm. Heights are from the half board's top, square to the plate."""
# the plate, floating between foam pads
PLATE, BOARD = 5.0, 1.6                 # its top, and the board under it
FLANGE, FLANGE_IN = 2.0, 6.0            # its thin edge, and how far in that goes
SEAM = PLATE - FLANGE                   # the flange's underside, and where frame and tub meet
PAD = 2.1                               # a 3 mm foam pad, squeezed by 30 %
MOVES = 0.8                             # how far plate and board can go up or down
SWITCH, CLIP, CLIP_ROOM = 14.0, 1.5, (5.5, 0.8)     # a switch's hole, the rim its clips hold, and the room behind that

# round it
BOARD_IN, FLOAT, WALL = 5.0, 0.6, 3.0   # the board inside the plate's edge, the gap round the plate, the wall
ROUNDING, CORNER = 30.0, 5.0            # what leaving out a corner of the outline may add, in mm2: a rounded one goes, a step in the
                                        # keys stays. And how far from a sharp corner it is cut off
TOP, BEVEL = 11.0, 4.0                  # the frame's top, and how far in its slope goes
FLOOR, UNDER_BOARD = 2.5, 5.0           # the floor, and from the board's top down to it at the low edge
UNDER_KEYS = 9.0                        # from the board down to the floor under the keys, wherever the tent leaves more
NOTCH = 8.0, 24.0                       # in that floor, beside the battery: how far in it goes, and its width
SHEET, SHEET_GAP = 6.0, 1.0             # the foam that lies on it, and how far that stays from what stands on the floor
LEDGE_IN, LEDGE, SLOPE = 4.5, 1.0, 60.0 # the pads' seat: how far in, how thick, and the angle under it that prints without support
LIP, LIP_DEEP, LIP_GAP = 1.1, 1.4, 0.2  # what goes from the frame into the tub's wall and lines the two up
KEYS_GAP, PART_GAP, FIT = 0.5, 0.8, 0.2 # PART_GAP: more than FLOAT, so that nothing hits the board

# M3 x 12, countersunk, from below through the tub into the frame
SCREWS, SCREW_IN = 7, 4.95              # how many, and how far in from the outer edge
INSERT, INSERT_DEEP, BOSS = 2.3, 4.5, 4.0           # radius and depth of a 5 x 4 insert's hole, and what is round it
SCREW, POST = 1.7, 2.85                 # radius of the screw's hole, and of the tub's post beside the board
HEAD, HEAD_POST, HEAD_TOP = 3.2, 4.4, -4.2          # the same round the head, whose cone ends at HEAD_TOP

# the lid over the bay and the controller, its edge a slope that lies in the frame's; M2 x 6, countersunk, from above
LID, LID_SLOPE, RIB = 2.0, 1.0, 1.9     # its thickness, how much narrower it is below, and the rib along the keys
LID_FRONT = 0.3                         # how much further than the bay it goes to the front, for a rim round a module's pocket
LID_TAB, LID_HEAD, LID_SCREW = 3.2, 2.0, 1.15       # radii: the lid round a screw, the head, the hole
LID_NOTCH, LID_NECK = 5.0, 7.0          # the frame round a tab, up to where the lid itself begins, and the tab's length
SMALL_HEAD = 1.9, 1.6                   # an M2 pan head: its radius and height
SMALL_INSERT, SMALL_INSERT_DEEP, SMALL_BOSS = 1.6, 4.2, 2.75          # deep enough for an M2 x 5 through a thin board
EDGE = 0.4                              # the first layers on the printer's bed come out wider: holes open up that far from it
LID_INSERT_TOP, LID_INSERT_WAY = 7.4, 1.95           # its insert is set below where the tab's groove ends, down a wider hole
INSERT_LONG, SMALL_INSERT_LONG = 4.0, 3.0
THIN = 8.0                              # a strip of the plate narrower than this would only dangle

# what comes in from outside
HEADER, CONTROLLER = 2.5, 3.2           # under the controller, and its thickness: its USB port is sunk into it
PLUG, PLUG_GAP = (12.35, 6.5), 0.8      # the largest USB-C plug body USB-IF allows (compliance document, table B-1), and the
                                        # room round it: a plug moves with the board
JACK_UP, LEVER_UP = 1.88, 2.5           # the middle of the link jack's opening, and of the switch's lever
LEVER, LEVER_TRAVEL = 1.5, 2.0
FINGER, FINGER_LOW = (15.0, 10.0), 2.0  # the switch's opening on the outside, and how much lower than the lever it is there
RESET, RESET_TUBE = 1.2, 2.6            # radii: for a paper clip, and the tube that guides it

BATTERY, CRADLE, CRADLE_WALL = (32.0, 37.0), 4.0, 1.6           # a 30 x 35 cell with room round it, on the floor
THREAD = 20.0                           # how much of its frame is open on two sides, so that a thread can cut the tape under it
PILLAR = 3.0                            # radius
FOOT, FOOT_RING = 5.0, (0.6, 0.4)        # radius of a stick-on foot; the groove round it, how wide and how deep
CABLE = (11.5, 1.0)                      # a module's flat cable: its width, and the room it needs over the board
DEEP = 80.0                             # further down than any case

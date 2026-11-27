#!/usr/bin/env python3
"""
MAPA enclosure plates — shared geometry ("plate" frame).

One PCB design is used for both the top and the bottom plate, mounted the
same way up:
  front side (F): engraving + logo, visible on top of the enclosure;
  back side (B):  connector labels, visible under the enclosure.
The ESP32-Audio-Kit is held between them by M3 standoffs in its four holes.

Plate frame: top view, origin at the front-left corner of the plate,
x to the right, y to the back (antenna), millimetres. Board dimensions come
from board/generate.py (board frame), shifted by OFF.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "board"))
import generate as C  # noqa: E402  board dimensions: single source of truth

# --- plate ----------------------------------------------------------------
W, D = C.BOARD["pcb"]["w"], C.BOARD["pcb"]["d"]   # = board outline
RADIUS = C.BOARD["pcb"]["radius"]
OFF = (0.0, 0.0)           # the plate has exactly the board's outline
                           # (the module overhangs 6 mm at the back: antenna in free air)

# --- standoffs (for the bill of materials) --------------------------------
STANDOFF_BELOW = 12.0      # under the board: 4 mm through-hole joints + room for a flat LiPo
STANDOFF_ABOVE = 12.0      # above: GPIO header 8.5 mm, vertical BAT / speaker plugs
HOLE_M3 = 3.2
SCREW_HEAD = 6.0           # M3 button-head screw (ISO 7380: 5.7): keep-out around the holes


def b2p(x, y):
    """Board frame -> plate frame."""
    return (x + OFF[0], y + OFF[1])


HOLES = [b2p(x, y) for x, y in C.BOARD["holes"]["pos"]]

# Connectors labelled on side B (board frame): (label, side, position along the edge).
IO = [
    ("SD card", "left", 52.3),
    ("USB console", "left", 37.6),
    ("USB power", "left", 23.3),
    ("battery", "left", 13.1),
    ("headphones", "right", 55.2),
    ("line in", "right", 44.6),
]

# Buttons labelled on side B (name on the board -> boxed label). KEY1 switches the
# bird on and off (firmware: power.c); 1, 2, 3 = KEY6, KEY5, KEY4, in reading order
# under the enclosure. BOOT, KEY2 and KEY3 are not labelled.
# Positions: board/generate.py (BUTTONS).
_B = C.BUTTONS
BUTTON_LABELS = [(label, b2p(_B["x0"] + _B["names"].index(name) * _B["pitch"], _B["y"]))
                 for name, label in [("RST", "RST"), ("KEY1", "ON/OFF"), ("KEY6", "1"), ("KEY5", "2"), ("KEY4", "3")]]

# Logos on side B ("seen from below" frame, u from left to right under the
# enclosure): (name, centre u, centre v, width). Image artwork/logo_<name>.png, ink
# in black; without an image, artwork.py writes the name in Futura Bold (micromonde).
BOTTOM_LOGOS = [
    ("ondulab", W / 2 - 11.5, 22.5, 18.0),
    ("micromonde", W / 2 + 11.5, 22.5, 18.0),
]

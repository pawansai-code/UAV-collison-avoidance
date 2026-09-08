#!/usr/bin/env python3

from typing import Tuple


# Geographic coordinate:
# (latitude, longitude)
LatLon = Tuple[float, float]


# Survey waypoint:
# (latitude, longitude, altitude)
Waypoint = Tuple[float, float, float]


# Local metric coordinate:
# (x, y) in meters
XY = Tuple[float, float]


# Transect:
# ((x1, y1), (x2, y2))
Transect = Tuple[XY, XY]
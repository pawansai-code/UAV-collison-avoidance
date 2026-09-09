#!/usr/bin/env python3

from dataclasses import dataclass
from typing import List, Tuple


# Geographic coordinate:
# (latitude, longitude)
LatLon = Tuple[float, float]


# Waypoint:
# (latitude, longitude, altitude)
Waypoint = Tuple[float, float, float]


# Local metric coordinate:
# (x, y) in meters
XY = Tuple[float, float]


# Transect:
# ((x1, y1), (x2, y2))
Transect = Tuple[XY, XY]


@dataclass(frozen=True)
class Drone:
    """
    Drone information required for delivery planning.
    """

    id: str

    # (latitude, longitude, altitude)
    current_location: Waypoint

    # (latitude, longitude, altitude)
    base_location: Waypoint


@dataclass(frozen=True)
class Survivor:
    """
    Survivor location detected during survey.

    Survivors do not have altitude.
    """

    location: LatLon


@dataclass
class DeliveryRoute:
    """
    Optimized delivery route for one drone.
    """

    drone_id: str

    # Survivor waypoints + final base waypoint
    # All contain latitude, longitude, altitude.
    waypoints: List[Waypoint]

    # Horizontal flight distance in meters.
    distance: float
"""
RudraYantramanav NIDAR Drone Software System
Package: karna_coordination
Test Suite: test_mission_planner.py

Automated unit tests validating waypoint synthesis and intersecting trajectory generation.
"""

import pytest
from mavros_msgs.msg import Waypoint
from karna_coordination.mission_planner import (
    create_waypoint,
    create_speed_waypoint,
    generate_intersecting_trajectories,
)
from karna_coordination.math_utils import calculate_distance


def test_create_waypoint():
    """Verify Waypoint fields are properly initialized according to MAVLink standard."""
    wp = create_waypoint(16, 47.398, 8.546, 12.5, is_current=True, autocontinue=True)
    assert wp.command == 16
    assert wp.x_lat == pytest.approx(47.398)
    assert wp.y_long == pytest.approx(8.546)
    assert wp.z_alt == pytest.approx(12.5)
    assert wp.frame == Waypoint.FRAME_GLOBAL_REL_ALT
    assert wp.is_current is True
    assert wp.autocontinue is True
    assert wp.param2 == 2.0  # Acceptance radius


def test_create_speed_waypoint():
    """Verify DO_CHANGE_SPEED command waypoint."""
    wp = create_speed_waypoint(2.5)
    assert wp.command == 178
    assert wp.frame == Waypoint.FRAME_MISSION
    assert wp.param1 == 1.0  # Ground speed
    assert wp.param2 == pytest.approx(2.5)


def test_generate_intersecting_trajectories_standard():
    """Verify trajectory generation for standard separate pads (separation >= 10m)."""
    lat1, lon1 = 47.3980, 8.5460
    # Pad 2 at (40m East, 40m North)
    lat2 = lat1 + (40.0 / 111139.0)
    lon2 = lon1 + (40.0 / (111139.0 * 0.6769))

    wps1, wps2 = generate_intersecting_trajectories(
        lat1, lon1, lat2, lon2,
        altitude=15.0,
        intersection_distance=40.0,
        speed_mps=1.5
    )

    assert len(wps1) == 3
    assert len(wps2) == 3

    # Check takeoff waypoints
    assert wps1[0].command == 22
    assert wps2[0].command == 22
    assert wps1[0].z_alt == 15.0
    assert wps2[0].z_alt == 15.0

    # Check speed waypoints
    assert wps1[1].command == 178
    assert wps1[1].param2 == pytest.approx(1.5)
    assert wps2[1].command == 178
    assert wps2[1].param2 == pytest.approx(1.5)

    # Check target waypoint commands
    assert wps1[2].command == 16
    assert wps2[2].command == 16


def test_generate_intersecting_trajectories_close_pads():
    """Verify trajectory generation when initial pads are adjacent (< 10m)."""
    lat1, lon1 = 47.3980, 8.5460
    lat2, lon2 = lat1 + (3.0 / 111139.0), lon1

    wps1, wps2 = generate_intersecting_trajectories(
        lat1, lon1, lat2, lon2,
        altitude=10.0,
        intersection_distance=30.0,
        speed_mps=1.0
    )

    # Drone 2 gets an extra offset waypoint to create crossing path
    assert len(wps1) == 3
    assert len(wps2) == 4

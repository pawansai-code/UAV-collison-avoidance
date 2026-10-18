"""
RudraYantramanav NIDAR Drone Software System
Package: karna_coordination
Test Suite: test_psca_fsm.py

Automated unit tests validating the Priority-Based Sequential Collision Avoidance (PSCA)
state machine transitions, deterministic priority resolution, stopping verification,
clearance gating, timeouts, and telemetry loss handling.
"""

import time
import pytest
import rclpy
from karna_interfaces.msg import UAVState
from karna_coordination.fleet_coordinator import FleetCoordinator, PSCAState
from karna_coordination.math_utils import xy_to_lat_lon


@pytest.fixture(scope="module")
def rclpy_init():
    """Manage rclpy lifecycle for the test session."""
    rclpy.init()
    yield
    rclpy.shutdown()


def create_state_msg(
    uav_id: str,
    lat: float,
    lon: float,
    vx: float,
    vy: float,
    alt: float = 10.0
) -> UAVState:
    """Helper to synthesize test UAVState message."""
    s = UAVState()
    s.uav_id = uav_id
    s.latitude = float(lat)
    s.longitude = float(lon)
    s.altitude = float(alt)
    s.velocity_x = float(vx)
    s.velocity_y = float(vy)
    s.velocity_z = 0.0
    s.flight_state = "HEALTHY"
    return s


def test_initial_state(rclpy_init):
    """Coordinator must initialize in MONITORING state."""
    node = FleetCoordinator()
    try:
        assert node.fsm_state == PSCAState.MONITORING
        assert node.winner_drone is None
        assert node.yielding_drone is None
    finally:
        node.destroy_node()


# Scenario 3: Priority UAV selection when both priority orders are tested
def test_scenario3_priority_order_karna01_first(rclpy_init):
    """When priority_order is ['karna_01', 'karna_02'], karna_01 must be the winner."""
    node = FleetCoordinator()
    try:
        node.priority_order = ["karna_01", "karna_02"]
        node.fsm_state = PSCAState.PRIORITY_DISPATCH
        node._handle_priority_dispatch("karna_01", "karna_02")
        assert node.winner_drone == "karna_01"
        assert node.yielding_drone == "karna_02"
        assert node.fsm_state == PSCAState.CLEARANCE_VERIFICATION
    finally:
        node.destroy_node()


def test_scenario3_priority_order_karna02_first(rclpy_init):
    """When priority_order is ['karna_02', 'karna_01'], karna_02 must be the winner."""
    node = FleetCoordinator()
    try:
        node.priority_order = ["karna_02", "karna_01"]
        node.fsm_state = PSCAState.PRIORITY_DISPATCH
        node._handle_priority_dispatch("karna_01", "karna_02")
        assert node.winner_drone == "karna_02"
        assert node.yielding_drone == "karna_01"
        assert node.fsm_state == PSCAState.CLEARANCE_VERIFICATION
    finally:
        node.destroy_node()


# Safe Hold Settling & Verified Stopping
def test_safe_hold_settling_with_speed_verification(rclpy_init):
    """UAVs must remain in SAFE_HOLD until hold time elapsed AND speeds decelerate."""
    node = FleetCoordinator()
    try:
        node.fsm_state = PSCAState.SAFE_HOLD
        now = node._now_seconds()
        node.hold_start_time = now

        # Case 1: Just started hold with high velocity -> must stay in SAFE_HOLD
        s1 = create_state_msg("karna_01", 47.398, 8.546, vx=0.0, vy=2.0)
        s2 = create_state_msg("karna_02", 47.3982, 8.546, vx=0.0, vy=-2.0)
        node._handle_safe_hold("karna_01", "karna_02", s1, s2)
        assert node.fsm_state == PSCAState.SAFE_HOLD

        # Case 2: Time elapsed, but drone still moving (speed 1.5 m/s > max 0.4 m/s) -> stay in SAFE_HOLD
        node.hold_start_time = now - 2.5
        node._handle_safe_hold("karna_01", "karna_02", s1, s2)
        assert node.fsm_state == PSCAState.SAFE_HOLD

        # Case 3: Time elapsed AND momentum settled (speed 0.1 m/s <= 0.4 m/s) -> advance to PRIORITY_DISPATCH
        s1_stopped = create_state_msg("karna_01", 47.398, 8.546, vx=0.0, vy=0.1)
        s2_stopped = create_state_msg("karna_02", 47.3982, 8.546, vx=0.0, vy=0.1)
        node._handle_safe_hold("karna_01", "karna_02", s1_stopped, s2_stopped)
        assert node.fsm_state == PSCAState.PRIORITY_DISPATCH
    finally:
        node.destroy_node()


# Scenario 11: Yielding UAV not releasing before clearance is verified
def test_scenario11_yielding_uav_held_until_clearance_verified(rclpy_init):
    """Yielding UAV must NOT be released if separation < safe_release_dist or vehicle is within CZ."""
    node = FleetCoordinator()
    try:
        node.fsm_state = PSCAState.CLEARANCE_VERIFICATION
        node.winner_drone = "karna_01"
        node.yielding_drone = "karna_02"
        now = node._now_seconds()
        node.dispatch_start_time = now - 4.0  # 4s elapsed (sufficient transit time)

        cz_lat, cz_lon = 47.3980, 8.5460
        node.intersection_point = (cz_lat, cz_lon)
        node.cz_radius = 15.0
        node.safe_release_dist = 20.0

        # Subtest A: Winner is only 10m from CZ center (< cz_radius) -> NOT cleared
        w_lat, w_lon = xy_to_lat_lon(cz_lat, cz_lon, dx_east=0.0, dy_north=10.0)
        node.latest_states["karna_01"] = create_state_msg("karna_01", w_lat, w_lon, vx=0.0, vy=2.0)
        node.latest_states["karna_02"] = create_state_msg("karna_02", cz_lat, cz_lon, vx=0.0, vy=0.0)

        node._handle_clearance_verification(separation=10.0)
        assert node.fsm_state == PSCAState.CLEARANCE_VERIFICATION

        # Subtest B: Winner is outside CZ (25m North, departing vy=2.0) AND separation >= 20m -> CLEARED!
        w_lat_clear, w_lon_clear = xy_to_lat_lon(cz_lat, cz_lon, dx_east=0.0, dy_north=25.0)
        node.latest_states["karna_01"] = create_state_msg("karna_01", w_lat_clear, w_lon_clear, vx=0.0, vy=2.0)

        node._handle_clearance_verification(separation=25.0)
        assert node.fsm_state == PSCAState.YIELD_RELEASE
    finally:
        node.destroy_node()


# Scenario 10: Priority UAV failing to clear the conflict area (Timeout failsafe)
def test_scenario10_priority_uav_clearance_timeout(rclpy_init):
    """If priority UAV takes longer than clearance_timeout, transition to SAFETY_HOLD_TIMEOUT."""
    node = FleetCoordinator()
    try:
        node.fsm_state = PSCAState.CLEARANCE_VERIFICATION
        node.winner_drone = "karna_01"
        node.yielding_drone = "karna_02"
        node.clearance_timeout = 30.0

        cz_lat, cz_lon = 47.3980, 8.5460
        node.intersection_point = (cz_lat, cz_lon)
        # Winner is stuck inside CZ
        node.latest_states["karna_01"] = create_state_msg("karna_01", cz_lat, cz_lon, vx=0.0, vy=0.0)
        node.latest_states["karna_02"] = create_state_msg("karna_02", cz_lat, cz_lon, vx=0.0, vy=0.0)

        # Elapsed time exceeds timeout (35.0s > 30.0s)
        node.dispatch_start_time = node._now_seconds() - 35.0
        node._handle_clearance_verification(separation=5.0)

        assert node.fsm_state == PSCAState.SAFETY_HOLD_TIMEOUT
    finally:
        node.destroy_node()


# Scenario 14: Recovery from a resolved conflict without repeated transitions (Cooldown)
def test_scenario14_cooldown_and_recovery(rclpy_init):
    """After yield release, coordinator enters COOLDOWN and returns cleanly to MONITORING."""
    node = FleetCoordinator()
    try:
        node.fsm_state = PSCAState.YIELD_RELEASE
        node.yielding_drone = "karna_02"
        node.cooldown_duration = 5.0

        # Yield release transitions to COOLDOWN
        node._handle_yield_release()
        assert node.fsm_state == PSCAState.COOLDOWN
        now = node._now_seconds()
        node.cooldown_start_time = now

        # Subtest: within cooldown window -> stay in COOLDOWN
        node._handle_cooldown(separation=30.0)
        assert node.fsm_state == PSCAState.COOLDOWN

        # Subtest: cooldown window elapsed -> transition back to MONITORING
        node.cooldown_start_time = now - 6.0
        node._handle_cooldown(separation=35.0)
        assert node.fsm_state == PSCAState.MONITORING
        assert node.intersection_point is None
    finally:
        node.destroy_node()


# Scenario 9: Mode-change service failure / rejection handling
def test_scenario9_mode_service_unavailable_handled_safely(rclpy_init):
    """DroneInterface must handle unavailable services gracefully without throwing exceptions."""
    node = FleetCoordinator()
    try:
        drone = node.drones["karna_01"]
        # With no MAVROS running, service is not ready -> set_mode should return False cleanly
        success = drone.set_mode("AUTO.HOLD")
        assert success is False

        armed_success = drone.arm(True)
        assert armed_success is False
    finally:
        node.destroy_node()


# Scenario 12: Telemetry dropout during the resolution sequence
def test_scenario12_telemetry_dropout_during_active_resolution(rclpy_init):
    """If telemetry drops out during CLEARANCE_VERIFICATION, coordinator commands hold and halts progression."""
    node = FleetCoordinator()
    try:
        node.fsm_state = PSCAState.CLEARANCE_VERIFICATION
        node.winner_drone = "karna_01"
        node.yielding_drone = "karna_02"
        node.max_telemetry_age = 2.0

        now = node._now_seconds()
        # Fresh initial telemetry
        node.latest_states["karna_01"] = create_state_msg("karna_01", 47.398, 8.546, vx=1.0, vy=0.0)
        node.latest_states["karna_02"] = create_state_msg("karna_02", 47.398, 8.547, vx=0.0, vy=0.0)

        # Drop out telemetry for karna_02 (> 2.0s age)
        node.last_state_rx_time["karna_01"] = now - 0.1
        node.last_state_rx_time["karna_02"] = now - 4.5  # Stale!

        # Run FSM cycle
        node.run_psca_fsm()

        # Must NOT advance to YIELD_RELEASE; must remain in CLEARANCE_VERIFICATION
        assert node.fsm_state == PSCAState.CLEARANCE_VERIFICATION
    finally:
        node.destroy_node()


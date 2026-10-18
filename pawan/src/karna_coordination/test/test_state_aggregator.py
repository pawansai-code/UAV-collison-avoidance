"""
RudraYantramanav NIDAR Drone Software System
Package: karna_coordination
Test Suite: test_state_aggregator.py

Automated unit tests validating StateAggregator data processing:
- Scenario 5: Stale GPS for one UAV
- Scenario 6: Stale velocity for one UAV
- Scenario 7: Invalid or NaN telemetry rejection
- Scenario 8: GPS-derived velocity fallback and outlier rejection
"""

import math
import pytest
import rclpy
from sensor_msgs.msg import NavSatFix, NavSatStatus
from geometry_msgs.msg import TwistStamped
from karna_coordination.state_aggregator import StateAggregator


@pytest.fixture(scope="module")
def rclpy_init():
    rclpy.init()
    yield
    rclpy.shutdown()


def create_navsatfix(lat: float, lon: float, alt: float, status: int = NavSatStatus.STATUS_FIX) -> NavSatFix:
    msg = NavSatFix()
    msg.status.status = status
    msg.latitude = float(lat)
    msg.longitude = float(lon)
    msg.altitude = float(alt)
    return msg


def create_twist(vx: float, vy: float, vz: float = 0.0) -> TwistStamped:
    msg = TwistStamped()
    msg.twist.linear.x = float(vx)
    msg.twist.linear.y = float(vy)
    msg.twist.linear.z = float(vz)
    return msg


class TestStateAggregator:
    """Validation of StateAggregator data intake, filtering, and telemetry health."""

    def test_scenario7_gps_nan_and_zeros_rejected(self, rclpy_init):
        """NaN and (0.0, 0.0) GPS fixes must be rejected without creating valid fix."""
        node = StateAggregator()
        try:
            rec = node.records["karna_01"]
            assert not rec.has_valid_fix

            # Send NaN latitude
            nan_msg = create_navsatfix(float('nan'), 8.546, 10.0)
            node.gps_callback(nan_msg, "karna_01")
            assert not rec.has_valid_fix

            # Send (0.0, 0.0)
            zero_msg = create_navsatfix(0.0, 0.0, 10.0)
            node.gps_callback(zero_msg, "karna_01")
            assert not rec.has_valid_fix

            # Send STATUS_NO_FIX
            no_fix_msg = create_navsatfix(47.398, 8.546, 10.0, status=NavSatStatus.STATUS_NO_FIX)
            node.gps_callback(no_fix_msg, "karna_01")
            assert not rec.has_valid_fix

            # Send valid fix
            valid_msg = create_navsatfix(47.398, 8.546, 10.0, status=NavSatStatus.STATUS_FIX)
            node.gps_callback(valid_msg, "karna_01")
            assert rec.has_valid_fix
            assert rec.latitude == 47.398
        finally:
            node.destroy_node()

    def test_scenario7_velocity_nan_rejected(self, rclpy_init):
        """TwistStamped messages with NaN values must be rejected."""
        node = StateAggregator()
        try:
            rec = node.records["karna_01"]
            rec.velocity_x = 1.0
            rec.velocity_y = 2.0

            nan_twist = create_twist(float('nan'), 2.0, 0.0)
            node.local_vel_callback(nan_twist, "karna_01")
            # Must remain unchanged
            assert rec.velocity_x == 1.0
            assert rec.velocity_y == 2.0
        finally:
            node.destroy_node()

    def test_scenario8_gps_velocity_fallback_and_jump_rejection(self, rclpy_init):
        """Numerical GPS velocity must activate when direct velocity is absent and reject spikes."""
        node = StateAggregator()
        try:
            rec = node.records["karna_01"]
            node.max_plausible_speed = 25.0

            # Initial GPS fix
            now = node._now_seconds()
            rec.prev_gps_sample = (47.398000, 8.546000, now - 0.2)
            rec.last_direct_vel_rx_time = now - 1.0  # Direct vel absent > 0.5s

            # Subtest A: Plausible movement (delta 0.4m in 0.2s = 2.0 m/s)
            d_lat = 0.4 / 111139.0
            gps_next = create_navsatfix(47.398000 + d_lat, 8.546000, 10.0)
            node.gps_callback(gps_next, "karna_01")

            assert rec.velocity_source == "NUMERICAL_GPS"
            assert rec.velocity_y > 0.5
            assert rec.velocity_y < 5.0

            # Subtest B: Outlier GPS jump (e.g. 500 meters in 0.1s -> speed > 500 m/s)
            rec.prev_gps_sample = (47.398000, 8.546000, node._now_seconds() - 0.1)
            big_jump_msg = create_navsatfix(47.398000 + 0.01, 8.546000, 10.0)  # ~1111m jump
            prev_vy = rec.velocity_y
            node.gps_callback(big_jump_msg, "karna_01")
            # Outlier jump must be rejected; velocity must not be set to ~11000 m/s
            assert rec.velocity_y == prev_vy
        finally:
            node.destroy_node()

    def test_scenario5_and_6_telemetry_staleness_detection(self, rclpy_init):
        """Node must detect stale GPS and stale velocity independently."""
        node = StateAggregator()
        try:
            rec = node.records["karna_01"]
            rec.has_valid_fix = True
            rec.latitude = 47.398
            rec.longitude = 8.546
            node.stale_threshold = 2.0

            now = node._now_seconds()

            # Case 1: Fresh telemetry
            rec.last_gps_rx_time = now - 0.1
            rec.last_vel_rx_time = now - 0.1
            rec.velocity_source = "DIRECT_LOCAL"
            node.publish_states()
            assert "HEALTHY" in rec.flight_state

            # Case 2: Stale GPS (> 2.0s) but fresh velocity
            rec.last_gps_rx_time = now - 3.5
            rec.last_vel_rx_time = now - 0.1
            node.publish_states()
            assert rec.flight_state == "STALE_GPS"

            # Case 3: Fresh GPS but stale velocity (> 2.0s)
            rec.last_gps_rx_time = now - 0.1
            rec.last_vel_rx_time = now - 4.0
            node.publish_states()
            assert rec.flight_state == "STALE_VELOCITY"
        finally:
            node.destroy_node()

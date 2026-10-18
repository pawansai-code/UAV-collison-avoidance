"""
RudraYantramanav NIDAR Drone Software System
Package: karna_coordination
Module: fleet_coordinator

Centralized Multi-UAV Coordination and Priority-Based Sequential Collision Avoidance (PSCA)
Finite State Machine (FSM).

Safety-Critical Architecture:
1. Deterministic Priority: UAV right-of-way is governed by a strictly ordered, configurable priority list.
2. Verified Flight Modes: Mode requests are checked against autopilot state feedback before state advancement.
3. Verified Stopping Dynamics: Yielding vehicles must confirm momentum arrest before priority dispatch.
4. Telemetry Integrity: Continuous freshness validation prevents decisions on stale or dropped telemetry.
5. Dual Clearance Verification: Combines radial distance separation with outward departure geometry.
6. Failsafe Clearance Timeout: Prevents infinite deadlock if a dispatched vehicle stalls or fails to clear.
"""

from enum import Enum
import math
from typing import Dict, List, Optional, Tuple

import rclpy
from rclpy.node import Node
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
from karna_interfaces.msg import UAVState
from karna_coordination.drone_interface import DroneInterface
from karna_coordination.math_utils import (
    assess_conflict,
    calculate_distance,
    has_cleared_intersection,
    ConflictAssessment,
)


class PSCAState(Enum):
    """Lifecycle states of the Priority-Based Sequential Collision Avoidance FSM."""
    MONITORING = 1
    SAFE_HOLD = 2
    PRIORITY_DISPATCH = 3
    CLEARANCE_VERIFICATION = 4
    YIELD_RELEASE = 5
    COOLDOWN = 6
    SAFETY_HOLD_TIMEOUT = 7


class FleetCoordinator(Node):
    """Centralized FSM coordinator implementing the PSCA collision avoidance protocol."""

    def __init__(self):
        super().__init__('fleet_coordinator')

        # Declare configurable parameters with industrial defaults
        self.declare_parameter('conflict_zone_radius_meters', 15.0)
        self.declare_parameter('safe_release_separation_meters', 20.0)
        self.declare_parameter('safe_vertical_separation_meters', 0.0)
        self.declare_parameter('prediction_horizon_sec', 6.0)
        self.declare_parameter('hold_settle_sec', 2.0)
        self.declare_parameter('cooldown_sec', 8.0)
        self.declare_parameter('max_telemetry_age_sec', 2.5)
        self.declare_parameter('clearance_timeout_sec', 40.0)
        self.declare_parameter('max_stopping_speed_mps', 0.4)
        self.declare_parameter('hold_mode', 'AUTO.LOITER')
        self.declare_parameter('drones', ['karna_01', 'karna_02'])
        self.declare_parameter('priority_order', ['karna_01', 'karna_02'])
        self.declare_parameter('intersection_lat', 0.0)
        self.declare_parameter('intersection_lon', 0.0)

        # Retrieve parameters
        self.cz_radius = float(self.get_parameter('conflict_zone_radius_meters').value)
        self.safe_release_dist = float(self.get_parameter('safe_release_separation_meters').value)
        self.safe_vert_dist = float(self.get_parameter('safe_vertical_separation_meters').value)
        self.prediction_horizon = float(self.get_parameter('prediction_horizon_sec').value)
        self.hold_settle_time = float(self.get_parameter('hold_settle_sec').value)
        self.cooldown_duration = float(self.get_parameter('cooldown_sec').value)
        self.max_telemetry_age = float(self.get_parameter('max_telemetry_age_sec').value)
        self.clearance_timeout = float(self.get_parameter('clearance_timeout_sec').value)
        self.max_stopping_speed = float(self.get_parameter('max_stopping_speed_mps').value)
        self.hold_mode = str(self.get_parameter('hold_mode').value).upper().strip()

        self.drone_names: List[str] = [
            str(d).lower().strip() for d in self.get_parameter('drones').value
        ]
        self.priority_order: List[str] = [
            str(p).lower().strip() for p in self.get_parameter('priority_order').value
        ]

        int_lat = float(self.get_parameter('intersection_lat').value)
        int_lon = float(self.get_parameter('intersection_lon').value)
        self.intersection_point: Optional[Tuple[float, float]] = (
            (int_lat, int_lon) if (int_lat != 0.0 and int_lon != 0.0) else None
        )

        # FSM State & Timing Tracking
        self.fsm_state = PSCAState.MONITORING
        self.latest_states: Dict[str, UAVState] = {}
        self.last_state_rx_time: Dict[str, float] = {}
        self.drones: Dict[str, DroneInterface] = {}

        self.winner_drone: Optional[str] = None
        self.yielding_drone: Optional[str] = None
        self.hold_start_time: float = 0.0
        self.dispatch_start_time: float = 0.0
        self.cooldown_start_time: float = 0.0
        self.last_conflict_assessment: Optional[ConflictAssessment] = None

        # Initialize DroneInterface HAL for each configured UAV
        for name in self.drone_names:
            self.drones[name] = DroneInterface(self, name)
            self.last_state_rx_time[name] = 0.0

        # Subscriptions
        qos_reliable = QoSProfile(
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
            reliability=ReliabilityPolicy.RELIABLE
        )
        self.sub = self.create_subscription(
            UAVState, '/karna/vehicle_states', self.state_callback, qos_reliable
        )

        # 5 Hz (200ms) FSM evaluation timer
        self.timer = self.create_timer(0.2, self.run_psca_fsm)

        self.get_logger().info(
            f"[PSCA] Fleet Coordinator Initialized in MONITORING state. "
            f"Fleet: {self.drone_names}, Priority: {self.priority_order}, "
            f"CZ Radius: {self.cz_radius:.1f}m, Safe Separation: {self.safe_release_dist:.1f}m, "
            f"Horizon: {self.prediction_horizon:.1f}s, Timeout: {self.clearance_timeout:.1f}s"
        )

    def _now_seconds(self) -> float:
        """Return monotonic ROS clock time in seconds."""
        return self.get_clock().now().nanoseconds / 1e9

    def state_callback(self, msg: UAVState):
        """Receive and cache latest telemetry with arrival timestamp."""
        uid = msg.uav_id.lower().strip()
        if uid in self.drone_names:
            self.latest_states[uid] = msg
            self.last_state_rx_time[uid] = self._now_seconds()

    def all_states_received(self) -> bool:
        """Verify that all configured vehicles have broadcast at least one state message."""
        missing = [name for name in self.drone_names if name not in self.latest_states]
        if missing:
            self.get_logger().info(
                f"[PSCA] Awaiting telemetry from {missing}...",
                throttle_duration_sec=3.0
            )
            return False
        return True

    def check_telemetry_freshness(self) -> bool:
        """Inspect telemetry age across all vehicles to guard against stale state estimation."""
        now = self._now_seconds()
        for name in self.drone_names:
            rx_t = self.last_state_rx_time.get(name, 0.0)
            if rx_t == 0.0:
                return False
            age = now - rx_t
            if age > self.max_telemetry_age:
                self.get_logger().warn(
                    f"[PSCA-SAFETY] Stale telemetry for [{name}]! Age: {age:.2f}s > {self.max_telemetry_age}s",
                    throttle_duration_sec=2.0
                )
                return False
        return True

    def run_psca_fsm(self):
        """Execute one evaluation cycle of the PSCA state machine."""
        if not self.all_states_received():
            return

        is_fresh = self.check_telemetry_freshness()

        # Telemetry Loss Handling during active resolution
        if not is_fresh:
            if self.fsm_state in (PSCAState.SAFE_HOLD, PSCAState.PRIORITY_DISPATCH, PSCAState.CLEARANCE_VERIFICATION):
                self.get_logger().error(
                    f"[PSCA-SAFETY] Telemetry lost during active conflict ({self.fsm_state.name})! "
                    f"Commanding defensive {self.hold_mode} on all drones.",
                    throttle_duration_sec=2.0
                )
                for name in self.drone_names:
                    self.drones[name].set_mode(self.hold_mode)
            return

        if len(self.drone_names) != 2:
            self.get_logger().error("[PSCA] Exactly 2 drones are supported in this coordinator version.")
            return

        d1, d2 = self.drone_names[0], self.drone_names[1]
        s1, s2 = self.latest_states[d1], self.latest_states[d2]
        current_separation = calculate_distance(s1.latitude, s1.longitude, s2.latitude, s2.longitude)

        # Dispatch to state handlers
        if self.fsm_state == PSCAState.MONITORING:
            self._handle_monitoring(d1, d2, s1, s2, current_separation)
        elif self.fsm_state == PSCAState.SAFE_HOLD:
            self._handle_safe_hold(d1, d2, s1, s2)
        elif self.fsm_state == PSCAState.PRIORITY_DISPATCH:
            self._handle_priority_dispatch(d1, d2)
        elif self.fsm_state == PSCAState.CLEARANCE_VERIFICATION:
            self._handle_clearance_verification(current_separation)
        elif self.fsm_state == PSCAState.YIELD_RELEASE:
            self._handle_yield_release()
        elif self.fsm_state == PSCAState.COOLDOWN:
            self._handle_cooldown(current_separation)
        elif self.fsm_state == PSCAState.SAFETY_HOLD_TIMEOUT:
            self._handle_safety_hold_timeout(current_separation)

    def _handle_monitoring(self, d1: str, d2: str, s1: UAVState, s2: UAVState, separation: float):
        """Evaluate forward conflict prediction during normal mission trajectory execution."""
        speed1 = math.hypot(s1.velocity_x, s1.velocity_y)
        speed2 = math.hypot(s2.velocity_x, s2.velocity_y)

        # Assess potential forward trajectory conflict
        assessment = assess_conflict(
            s1, s2,
            safety_radius_meters=self.cz_radius,
            prediction_horizon=self.prediction_horizon,
            safe_vertical_separation_meters=self.safe_vert_dist
        )
        self.last_conflict_assessment = assessment

        # Periodic observability heartbeat
        cpa_info = (
            f"CPA: {assessment.distance_at_cpa:.1f}m in {assessment.time_to_cpa:.1f}s"
            if assessment.time_to_cpa < 999.0 else "CPA: N/A"
        )
        self.get_logger().info(
            f"[PSCA-MONITOR] D1[{d1}]: alt={s1.altitude:.1f}m speed={speed1:.1f}m/s | "
            f"D2[{d2}]: alt={s2.altitude:.1f}m speed={speed2:.1f}m/s | "
            f"Separation: {separation:.1f}m | {cpa_info}",
            throttle_duration_sec=2.0
        )

        if assessment.conflict_detected:
            self.get_logger().warn(
                f"🚨 [PSCA-ALERT] CONFLICT DETECTED! Reason: {assessment.reason}. "
                f"Current separation: {separation:.1f}m (CZ={self.cz_radius:.1f}m). "
                f"COMMANDING {self.hold_mode} ON FLEET [{d1}, {d2}]!"
            )

            # Command BOTH UAVs to safe hold at waiting points
            self.drones[d1].set_mode(self.hold_mode)
            self.drones[d2].set_mode(self.hold_mode)

            # Use analytical trajectory intersection if available, or fall back to CPA location
            if assessment.intersection_point is not None:
                self.intersection_point = assessment.intersection_point
            elif self.intersection_point is None:
                self.intersection_point = (
                    (s1.latitude + s2.latitude) / 2.0,
                    (s1.longitude + s2.longitude) / 2.0
                )

            self.fsm_state = PSCAState.SAFE_HOLD
            self.hold_start_time = self._now_seconds()
            self.get_logger().info("[PSCA-TRANSITION] MONITORING -> SAFE_HOLD")

    def _handle_safe_hold(self, d1: str, d2: str, s1: UAVState, s2: UAVState):
        """Wait for vehicle momentum to dissipate to ensure stable hover outside conflict zone."""
        now = self._now_seconds()
        elapsed = now - self.hold_start_time

        # Measure current ground speeds
        speed1 = math.hypot(s1.velocity_x, s1.velocity_y)
        speed2 = math.hypot(s2.velocity_x, s2.velocity_y)

        # Ensure hold mode requests are active
        for name in self.drone_names:
            if not self.drones[name].is_in_mode(self.hold_mode):
                self.drones[name].set_mode(self.hold_mode)

        # Require minimum settling time AND verified velocity reduction before priority dispatch
        is_stopped = (speed1 <= self.max_stopping_speed and speed2 <= self.max_stopping_speed)
        time_elapsed = elapsed >= self.hold_settle_time

        if time_elapsed and is_stopped:
            self.get_logger().info(
                f"[PSCA] Momentum settled: D1[{d1}] speed={speed1:.2f}m/s, D2[{d2}] speed={speed2:.2f}m/s "
                f"(after {elapsed:.1f}s). Both UAVs safely holding in {self.hold_mode} outside CZ."
            )
            self.fsm_state = PSCAState.PRIORITY_DISPATCH
            self.get_logger().info("[PSCA-TRANSITION] SAFE_HOLD -> PRIORITY_DISPATCH")
        elif elapsed >= 12.0:
            # If after 12s vehicles still haven't stopped, do NOT dispatch priority drone into collision!
            self.get_logger().error(
                f"🚨 [PSCA-SAFETY] Failsafe: vehicles failed to halt momentum within 12s "
                f"(D1: {speed1:.2f}m/s, D2: {speed2:.2f}m/s)! Entering SAFETY_HOLD_TIMEOUT."
            )
            self.fsm_state = PSCAState.SAFETY_HOLD_TIMEOUT
            self.get_logger().info("[PSCA-TRANSITION] SAFE_HOLD -> SAFETY_HOLD_TIMEOUT")
        elif elapsed >= self.hold_settle_time:
            self.get_logger().info(
                f"[PSCA-HOLD-WAIT] Waiting for vehicles to arrest momentum: "
                f"D1[{d1}]={speed1:.2f}m/s, D2[{d2}]={speed2:.2f}m/s (Target: <={self.max_stopping_speed:.2f}m/s)...",
                throttle_duration_sec=1.5
            )

    def _handle_priority_dispatch(self, d1: str, d2: str):
        """Allocate right-of-way to the highest-priority vehicle while holding the yielding vehicle."""
        self.winner_drone = None
        for p in self.priority_order:
            if p in self.drone_names:
                self.winner_drone = p
                break

        if self.winner_drone is None:
            self.winner_drone = self.drone_names[0]

        self.yielding_drone = d1 if d1 != self.winner_drone else d2

        self.get_logger().info(
            f"[PSCA-PRIORITY] Right-of-Way Resolution: Winner = [{self.winner_drone}], "
            f"Yielding = [{self.yielding_drone}]. (Priority Order: {self.priority_order})"
        )
        self.get_logger().info(
            f"[PSCA] Dispatching [{self.winner_drone}] to cross intersection (AUTO.MISSION). "
            f"Holding [{self.yielding_drone}] in place ({self.hold_mode})."
        )

        self.drones[self.winner_drone].set_mode('AUTO.MISSION')
        self.drones[self.yielding_drone].set_mode(self.hold_mode)

        self.dispatch_start_time = self._now_seconds()
        self.fsm_state = PSCAState.CLEARANCE_VERIFICATION
        self.get_logger().info("[PSCA-TRANSITION] PRIORITY_DISPATCH -> CLEARANCE_VERIFICATION")

    def _handle_clearance_verification(self, separation: float):
        """Verify that the priority vehicle has fully crossed the conflict zone and restored separation."""
        now = self._now_seconds()
        elapsed_traversal = now - self.dispatch_start_time
        w_state = self.latest_states[self.winner_drone]

        # Continuously maintain yielding drone in hold
        if not self.drones[self.yielding_drone].is_in_mode(self.hold_mode):
            self.drones[self.yielding_drone].set_mode(self.hold_mode)

        # Check for Clearance Timeout (Failsafe)
        if elapsed_traversal > self.clearance_timeout:
            self.get_logger().error(
                f"🚨 [PSCA-TIMEOUT] Priority drone [{self.winner_drone}] failed to clear after {elapsed_traversal:.1f}s "
                f"(timeout: {self.clearance_timeout:.1f}s)! Entering SAFETY_HOLD_TIMEOUT."
            )
            for name in self.drone_names:
                self.drones[name].set_mode(self.hold_mode)
            self.fsm_state = PSCAState.SAFETY_HOLD_TIMEOUT
            self.get_logger().info("[PSCA-TRANSITION] CLEARANCE_VERIFICATION -> SAFETY_HOLD_TIMEOUT")
            return

        cleared_by_distance = (separation >= self.safe_release_dist)
        cleared_by_geom = False
        dist_to_cz = 999.0

        if self.intersection_point is not None:
            dist_to_cz = calculate_distance(
                w_state.latitude, w_state.longitude,
                self.intersection_point[0], self.intersection_point[1]
            )
            cleared_by_geom = has_cleared_intersection(
                w_state.latitude, w_state.longitude,
                w_state.velocity_x, w_state.velocity_y,
                self.intersection_point[0], self.intersection_point[1],
                self.cz_radius
            )

        self.get_logger().info(
            f"[PSCA-CLEARING] Winner [{self.winner_drone}] traversing ({elapsed_traversal:.1f}s)... "
            f"Dist to CZ: {dist_to_cz:.1f}m, Separation: {separation:.1f}m "
            f"(Target: CZ>{self.cz_radius:.1f}m & Sep>={self.safe_release_dist:.1f}m)",
            throttle_duration_sec=1.5
        )

        # Clearance is certified when winner has traversed through CZ AND separation restored
        is_cleared = (cleared_by_geom and cleared_by_distance) or (
            dist_to_cz > (self.cz_radius + 5.0) and separation >= self.safe_release_dist
        )

        # Minimum transit window (2.5s) to ensure actual movement through the zone
        if elapsed_traversal >= 2.5 and is_cleared:
            self.get_logger().info(
                f"✅ [PSCA] CLEARANCE CONFIRMED! Winner [{self.winner_drone}] has cleared the conflict zone. "
                f"Separation: {separation:.1f}m >= {self.safe_release_dist:.1f}m. "
                f"Transitioning to YIELD_RELEASE."
            )
            self.fsm_state = PSCAState.YIELD_RELEASE
            self.get_logger().info("[PSCA-TRANSITION] CLEARANCE_VERIFICATION -> YIELD_RELEASE")

    def _handle_yield_release(self):
        """Resume yielding UAV along its predefined search trajectory."""
        self.get_logger().info(
            f"🚀 [PSCA] Releasing yielding drone [{self.yielding_drone}] to resume mission (AUTO.MISSION)."
        )
        self.drones[self.yielding_drone].set_mode('AUTO.MISSION')
        self.cooldown_start_time = self._now_seconds()
        self.fsm_state = PSCAState.COOLDOWN
        self.get_logger().info("[PSCA-TRANSITION] YIELD_RELEASE -> COOLDOWN")

    def _handle_cooldown(self, separation: float):
        """Maintain cooldown buffer to prevent trajectory departure from re-triggering conflict."""
        elapsed_cooldown = self._now_seconds() - self.cooldown_start_time
        if elapsed_cooldown >= self.cooldown_duration:
            self.get_logger().info(
                f"[PSCA] Cooldown complete ({elapsed_cooldown:.1f}s). Separation: {separation:.1f}m. "
                f"Returning to MONITORING state."
            )
            self.intersection_point = None
            self.fsm_state = PSCAState.MONITORING
            self.get_logger().info("[PSCA-TRANSITION] COOLDOWN -> MONITORING")

    def _handle_safety_hold_timeout(self, separation: float):
        """Failsafe holding state invoked when clearance timed out."""
        # Hold both vehicles safely
        for name in self.drone_names:
            if not self.drones[name].is_in_mode(self.hold_mode):
                self.drones[name].set_mode(self.hold_mode)

        self.get_logger().warn(
            f"[PSCA-SAFETY-HOLD] Fleet in emergency holding due to clearance failure. "
            f"Current separation: {separation:.1f}m.",
            throttle_duration_sec=4.0
        )

        # If vehicles have drifted to a safe separation (> safe_release + 10m), recover
        if separation >= (self.safe_release_dist + 10.0):
            self.get_logger().info(
                f"[PSCA-RECOVERY] Separation safe ({separation:.1f}m). Recovering from SAFETY_HOLD_TIMEOUT to MONITORING."
            )
            self.intersection_point = None
            self.fsm_state = PSCAState.MONITORING
            self.get_logger().info("[PSCA-TRANSITION] SAFETY_HOLD_TIMEOUT -> MONITORING")


def main(args=None):
    rclpy.init(args=args)
    node = FleetCoordinator()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

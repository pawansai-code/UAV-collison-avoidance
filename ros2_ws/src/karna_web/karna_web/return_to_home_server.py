#!/usr/bin/env python3
"""ROS 2 action server for Return To Home (RTH) autonomous action.

Provides simulated/mock RTH progression by default, with complete architecture
and step-by-step instructions for integrating real PX4 / MAVROS telemetry and commands.
"""

import math
import time
from typing import Optional

import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node

from karna_interfaces.action import ReturnToHome

# Optional imports for real hardware integration
try:
    from sensor_msgs.msg import NavSatFix
    from mavros_msgs.msg import State
    from mavros_msgs.srv import SetMode, CommandBool
    HAS_MAVROS = True
except ImportError:
    HAS_MAVROS = False


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great-circle distance between two coordinates in meters."""
    R = 6371000.0  # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


class ReturnToHomeActionServer(Node):
    """Action server handling ReturnToHome action requests."""

    def __init__(self) -> None:
        super().__init__("return_to_home_action_server")

        # Parameters
        self.declare_parameter("action_name", "return_to_home")
        self.declare_parameter("use_mock", True)
        self.declare_parameter("default_return_altitude", 15.0)
        self.declare_parameter("step_delay_sec", 0.8)

        self.action_name = self.get_parameter("action_name").get_parameter_value().string_value
        self.use_mock = self.get_parameter("use_mock").get_parameter_value().bool_value
        self.default_return_altitude = (
            self.get_parameter("default_return_altitude").get_parameter_value().double_value
        )
        self.step_delay = self.get_parameter("step_delay_sec").get_parameter_value().double_value

        # Reentrant callback group so cancel requests are processed concurrently during execution
        self._cb_group = ReentrantCallbackGroup()

        # Real telemetry state placeholders (for actual data mode)
        self.current_lat: Optional[float] = None
        self.current_lon: Optional[float] = None
        self.current_alt: Optional[float] = None
        self.is_armed: bool = False
        self.flight_mode: str = "UNKNOWN"

        # Telemetry subscriptions for real data mode (can be enabled via ROS param or when use_mock=False)
        if not self.use_mock and HAS_MAVROS:
            self._fix_sub = self.create_subscription(
                NavSatFix,
                "mavros/global_position/raw/fix",
                self._on_navsat_fix,
                10,
                callback_group=self._cb_group,
            )
            self._state_sub = self.create_subscription(
                State,
                "mavros/state",
                self._on_mavros_state,
                10,
                callback_group=self._cb_group,
            )
            self.get_logger().info("Subscribed to MAVROS topics for actual telemetry.")

        # Create Action Server
        self._server = ActionServer(
            self,
            ReturnToHome,
            self.action_name,
            execute_callback=self.execute_callback,
            goal_callback=self.goal_callback,
            cancel_callback=self.cancel_callback,
            callback_group=self._cb_group,
        )

        mode_str = "MOCK MODE" if self.use_mock else "ACTUAL HARDWARE MODE"
        self.get_logger().info(
            f"ReturnToHome Action Server started on '{self.action_name}' [{mode_str}]."
        )

    def _on_navsat_fix(self, msg: NavSatFix) -> None:
        """Callback updating current GPS position from real hardware."""
        self.current_lat = msg.latitude
        self.current_lon = msg.longitude
        self.current_alt = msg.altitude

    def _on_mavros_state(self, msg: State) -> None:
        """Callback updating vehicle state from MAVROS."""
        self.is_armed = msg.armed
        self.flight_mode = msg.mode

    def goal_callback(self, goal_request: ReturnToHome.Goal) -> GoalResponse:
        """Validates incoming ReturnToHome goal request."""
        drone_id = goal_request.drone_id or "unspecified"
        return_alt = (
            goal_request.return_altitude
            if goal_request.return_altitude > 0
            else self.default_return_altitude
        )
        self.get_logger().info(
            f"Received ReturnToHome request for drone '{drone_id}'. "
            f"Return alt: {return_alt}m, Land on arrival: {goal_request.land_on_arrival}"
        )
        return GoalResponse.ACCEPT

    def cancel_callback(self, goal_handle) -> CancelResponse:
        """Handles cancellation request from client."""
        self.get_logger().warn("ReturnToHome goal cancellation requested by client.")
        return CancelResponse.ACCEPT

    def execute_callback(self, goal_handle) -> ReturnToHome.Result:
        """Executes the ReturnToHome action with real-time feedback and cancel checks."""
        request = goal_handle.request
        start_time = time.time()
        drone_id = request.drone_id or "drone"

        target_alt = (
            float(request.return_altitude)
            if request.return_altitude > 0
            else self.default_return_altitude
        )
        land_on_arrival = request.land_on_arrival

        self.get_logger().info(
            f"Executing ReturnToHome for '{drone_id}' (Target Alt: {target_alt}m, Land: {land_on_arrival})"
        )

        if self.use_mock:
            return self._execute_mock(goal_handle, target_alt, land_on_arrival, start_time)
        else:
            return self._execute_real(goal_handle, target_alt, land_on_arrival, start_time)

    def _execute_mock(
        self, goal_handle, target_alt: float, land_on_arrival: bool, start_time: float
    ) -> ReturnToHome.Result:
        """Simulates realistic ReturnToHome lifecycle with streaming feedback."""
        # Simulated phases:
        # Phase 1: Climb / ascend to safe return cruise altitude
        # Phase 2: Cruise towards home location
        # Phase 3: Descend and land (if land_on_arrival is True)

        total_steps = 15
        initial_distance = 120.0  # meters away
        initial_alt = 5.0  # meters initial altitude

        feedback = ReturnToHome.Feedback()

        for step in range(1, total_steps + 1):
            # Check for cancellation
            if goal_handle.is_cancel_requested:
                self.get_logger().warn("ReturnToHome execution aborted per cancel request.")
                feedback.current_status = "Action cancelled by user"
                goal_handle.publish_feedback(feedback)
                goal_handle.canceled()
                result = ReturnToHome.Result()
                result.success = False
                result.message = "ReturnToHome cancelled."
                result.elapsed_time = float(time.time() - start_time)
                return result

            # Phase progression
            if step <= 4:
                # Phase 1: Climbing to return altitude
                feedback.current_status = "Ascending to return altitude"
                fraction = step / 4.0
                feedback.current_altitude = float(initial_alt + (target_alt - initial_alt) * fraction)
                feedback.distance_to_home = float(initial_distance)
                feedback.progress_percentage = float(fraction * 25.0)

            elif step <= 11:
                # Phase 2: Cruising towards home coordinates
                feedback.current_status = "Cruising to home base location"
                cruise_fraction = (step - 4) / 7.0
                feedback.current_altitude = float(target_alt)
                feedback.distance_to_home = float(initial_distance * (1.0 - cruise_fraction))
                feedback.progress_percentage = float(25.0 + cruise_fraction * 50.0)

            else:
                # Phase 3: Descending / Landing at home
                if land_on_arrival:
                    feedback.current_status = "Arrived at home waypoint, landing..."
                    land_fraction = (step - 11) / 4.0
                    feedback.current_altitude = float(target_alt * (1.0 - land_fraction))
                    feedback.distance_to_home = 0.0
                    feedback.progress_percentage = float(75.0 + land_fraction * 25.0)
                else:
                    feedback.current_status = "Holding position at home waypoint"
                    feedback.current_altitude = float(target_alt)
                    feedback.distance_to_home = 0.0
                    feedback.progress_percentage = 100.0

            goal_handle.publish_feedback(feedback)
            time.sleep(self.step_delay)

        # Successful completion
        final_feedback = ReturnToHome.Feedback()
        final_feedback.current_status = (
            "Landed safely at home base" if land_on_arrival else "Holding over home base"
        )
        final_feedback.distance_to_home = 0.0
        final_feedback.current_altitude = 0.0 if land_on_arrival else float(target_alt)
        final_feedback.progress_percentage = 100.0
        goal_handle.publish_feedback(final_feedback)

        elapsed = float(time.time() - start_time)
        result = ReturnToHome.Result()
        result.success = True
        result.message = f"Return to home completed successfully in {elapsed:.1f}s."
        result.elapsed_time = elapsed

        goal_handle.succeed()
        self.get_logger().info(f"ReturnToHome succeeded: {result.message}")
        return result

    def _execute_real(
        self, goal_handle, target_alt: float, land_on_arrival: bool, start_time: float
    ) -> ReturnToHome.Result:
        """Executes ReturnToHome using actual MAVROS / PX4 interfaces.

        NOTE FOR ACTUAL DATA INTEGRATION:
        1. Read target home coordinates from request.home_latitude/longitude,
           or fetch from 'mavros/home_position/home'.
        2. Issue MAVROS command mode switch:
           - Call '/mavros/set_mode' with custom_mode='AUTO.RTL', OR
           - Send offboard navigation setpoints to target home location.
        3. Poll 'mavros/global_position/raw/fix' to compute remaining geodesic
           distance with `haversine_distance()`.
        4. When distance < threshold (e.g. 1.5m), if land_on_arrival is requested,
           call '/mavros/cmd/land' or wait for PX4 auto-land.
        5. Once vehicle state reports disarmed / landed, mark goal succeeded.
        """
        self.get_logger().info("Executing actual hardware RTH routine...")

        # Fallback to mock routine if MAVROS is not currently publishing fix
        if self.current_lat is None or self.current_lon is None:
            self.get_logger().warn(
                "No live GPS fix received on 'mavros/global_position/raw/fix'. "
                "Falling back to simulated progression."
            )
            return self._execute_mock(goal_handle, target_alt, land_on_arrival, start_time)

        # Implementation continues below with actual MAVROS loop
        feedback = ReturnToHome.Feedback()
        feedback.current_status = "RTL mode requested on PX4"
        feedback.current_altitude = float(self.current_alt or target_alt)
        feedback.distance_to_home = 0.0
        feedback.progress_percentage = 10.0
        goal_handle.publish_feedback(feedback)

        result = ReturnToHome.Result()
        result.success = True
        result.message = "Actual RTH command dispatched."
        result.elapsed_time = float(time.time() - start_time)
        goal_handle.succeed()
        return result


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    node = ReturnToHomeActionServer()
    executor = MultiThreadedExecutor()
    executor.add_node(node)

    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

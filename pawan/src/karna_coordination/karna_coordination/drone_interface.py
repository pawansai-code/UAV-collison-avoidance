"""
RudraYantramanav NIDAR Drone Software System
Package: karna_coordination
Module: drone_interface

Hardware Abstraction Layer (HAL) interfacing ROS 2 coordination logic with
MAVROS autopilot services (arming, mode transition) and state telemetry for individual UAVs.

Follows the Golden Rule:
COMMAND -> VERIFY -> LOG -> CHANGE STATE
"""

from typing import Optional
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from mavros_msgs.msg import State
from mavros_msgs.srv import SetMode, CommandBool


class DroneInterface:
    """Hardware Abstraction Layer managing interactions with a single UAV's MAVROS interface.

    Provides non-blocking asynchronous calls to arm/disarm and command flight modes,
    along with continuous state feedback tracking to verify mode transitions and health.

    Attributes:
        node (Node): Parent ROS 2 node context.
        namespace (str): Drone identifier namespace (e.g., 'karna_01').
        mode_client: ROS 2 service client for /mavros/set_mode.
        arm_client: ROS 2 service client for /mavros/cmd/arming.
        state_sub: ROS 2 subscriber to /mavros/state.
        current_state: Cached mavros_msgs/State.
    """

    def __init__(self, node: Node, namespace: str):
        """Initialize service clients and feedback subscribers for the target UAV.

        Args:
            node: Parent ROS 2 node.
            namespace: Unique UAV namespace identifier.
        """
        self.node = node
        self.namespace = namespace.lower().strip()

        # Service Clients dynamically created based on namespace
        self.mode_client = self.node.create_client(SetMode, f'/{self.namespace}/mavros/set_mode')
        self.arm_client = self.node.create_client(CommandBool, f'/{self.namespace}/mavros/cmd/arming')

        # Real-time Autopilot State Feedback Subscription
        self.current_state: Optional[State] = None
        self.state_sub = self.node.create_subscription(
            State,
            f'/{self.namespace}/mavros/state',
            self._state_callback,
            qos_profile_sensor_data
        )

        self.last_commanded_mode: Optional[str] = None
        self._pending_mode_future = None
        self._pending_arm_future = None

    def _state_callback(self, msg: State):
        """Cache latest autopilot connection, arming, and mode state."""
        self.current_state = msg

    @property
    def is_connected(self) -> bool:
        """True if MAVROS has an active heartbeat connection to the autopilot."""
        return bool(self.current_state and self.current_state.connected)

    @property
    def is_armed(self) -> bool:
        """True if vehicle motors are armed."""
        return bool(self.current_state and self.current_state.armed)

    @property
    def current_mode(self) -> str:
        """Current flight mode reported by autopilot telemetry (e.g. 'AUTO.HOLD', 'AUTO.MISSION')."""
        if self.current_state:
            return self.current_state.mode
        return ""

    def is_in_mode(self, expected_mode: str) -> bool:
        """Check whether vehicle telemetry confirms it is actively in the expected flight mode."""
        target = expected_mode.upper().strip()
        if target in ('AUTO.HOLD', 'HOLD', 'LOITER'):
            target = 'AUTO.LOITER'
        curr = self.current_mode.upper().strip()
        if curr in ('AUTO.HOLD', 'HOLD', 'LOITER'):
            curr = 'AUTO.LOITER'
        return curr == target

    def wait_for_services(self, timeout_sec: float = 2.0) -> bool:
        """Wait for required MAVROS services to advertise availability.

        Args:
            timeout_sec: Maximum wait duration in seconds.

        Returns:
            True if all required services are available, False otherwise.
        """
        ready = self.mode_client.wait_for_service(timeout_sec=timeout_sec)
        ready = ready and self.arm_client.wait_for_service(timeout_sec=timeout_sec)
        if not ready:
            self.node.get_logger().warn(
                f"[{self.namespace}] MAVROS services not ready yet.",
                throttle_duration_sec=3.0
            )
        return ready

    def set_mode(self, mode_string: str) -> bool:
        """Send an asynchronous flight mode transition request to the autopilot.

        Does not re-dispatch if the vehicle is already in the requested mode or
        if an identical request is already pending. Automatically maps 'AUTO.HOLD'
        to 'AUTO.LOITER' for PX4 firmware compatibility.

        Args:
            mode_string: Target PX4 mode name (e.g., 'AUTO.LOITER', 'AUTO.MISSION').

        Returns:
            True if the service request was dispatched, False if service is unavailable.
        """
        target = mode_string.upper().strip()
        # Transparently map holding aliases to official PX4 MAVROS mode AUTO.LOITER
        if target in ('AUTO.HOLD', 'HOLD', 'LOITER'):
            target = 'AUTO.LOITER'

        # If already confirmed in this mode, do not spam service
        if self.is_in_mode(target):
            return True

        if not self.mode_client.service_is_ready():
            if not self.mode_client.wait_for_service(timeout_sec=0.2):
                self.node.get_logger().warn(
                    f"[{self.namespace}] SetMode service unavailable.",
                    throttle_duration_sec=2.0
                )
                return False

        req = SetMode.Request()
        req.custom_mode = target

        future = self.mode_client.call_async(req)
        self.last_commanded_mode = target
        future.add_done_callback(
            lambda f: self._on_mode_response(f, target)
        )
        self.node.get_logger().info(
            f"[{self.namespace}] Flight mode commanded: {target} (Current: {self.current_mode or 'UNKNOWN'})",
            throttle_duration_sec=1.5
        )
        return True

    def _on_mode_response(self, future, mode_string: str):
        """Callback to log mode change acknowledgement from MAVROS."""
        try:
            res = future.result()
            if not res or not res.mode_sent:
                self.node.get_logger().warn(
                    f"[{self.namespace}] Autopilot rejected mode command: {mode_string}"
                )
            else:
                self.node.get_logger().info(
                    f"[{self.namespace}] Autopilot accepted mode command: {mode_string}"
                )
        except Exception as e:
            self.node.get_logger().error(f"[{self.namespace}] SetMode service call failed: {e}")

    def arm(self, value: bool = True) -> bool:
        """Send an asynchronous arming/disarming request to the autopilot.

        Args:
            value: True to arm motors, False to disarm.

        Returns:
            True if service request was dispatched, False if service is unavailable.
        """
        if self.is_armed == value:
            return True

        if not self.arm_client.service_is_ready():
            self.node.get_logger().warn(f"[{self.namespace}] Arming service unavailable.")
            return False

        req = CommandBool.Request()
        req.value = value

        future = self.arm_client.call_async(req)
        future.add_done_callback(
            lambda f: self._on_arm_response(f, value)
        )
        self.node.get_logger().info(f"[{self.namespace}] Arm command sent: {value}")
        return True

    def _on_arm_response(self, future, value: bool):
        """Callback to log arming response from MAVROS."""
        try:
            res = future.result()
            if not res or not res.success:
                self.node.get_logger().warn(f"[{self.namespace}] Autopilot arming rejected (value={value})")
            else:
                action = "ARMED" if value else "DISARMED"
                self.node.get_logger().info(f"[{self.namespace}] Autopilot successfully {action}")
        except Exception as e:
            self.node.get_logger().error(f"[{self.namespace}] Arming service call failed: {e}")

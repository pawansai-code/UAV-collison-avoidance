#!/usr/bin/env python3
"""
Payload Relay Controller Node for Pixhawk 6C Mini (via MAVROS).

Controls 5 relays connected to the Pixhawk 6C Mini flight controller over serial port.
Each relay supplies a trigger/power pulse to a servo motor to open the payload drop gate
and then stops it after a configurable duration.
"""

import json
import threading
import time
from typing import Dict, List, Optional

import rclpy
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.node import Node
from std_msgs.msg import String, UInt8
from std_srvs.srv import SetBool, Trigger

# MAVROS Command service
from mavros_msgs.srv import CommandLong

# Optional custom interface if built
try:
    from karna_interfaces.srv import DropPayload
    HAS_CUSTOM_SRV = True
except ImportError:
    HAS_CUSTOM_SRV = False


# MAVLink Command Constants
MAV_CMD_DO_SET_RELAY = 181
MAV_CMD_DO_REPEAT_RELAY = 182
MAV_CMD_DO_SET_SERVO = 183


class PayloadRelayController(Node):
    """
    Manages 5 payload drop bays via Pixhawk 6C Mini relays using MAVROS.
    """

    def __init__(self) -> None:
        super().__init__("payload_relay_controller")

        self.cb_group = ReentrantCallbackGroup()

        # ==========================================
        # Parameters
        # ==========================================
        # Default relay channels on Pixhawk 6C Mini (FMU PWM Out pins 1-5 configured as Relays 0-4)
        self.declare_parameter("relay_channels", [0, 1, 2, 3, 4])
        # Pulse duration in seconds: just enough to open the gate before de-energizing
        self.declare_parameter("pulse_duration", 1.0)
        # MAVROS command service topic name
        self.declare_parameter("mavros_cmd_service", "/mavros/cmd/command")
        # Relay ON and OFF values (typically 1.0 for ON, 0.0 for OFF)
        self.declare_parameter("relay_on_value", 1.0)
        self.declare_parameter("relay_off_value", 0.0)
        # Total payload bays
        self.declare_parameter("total_payloads", 5)
        # Optional servo mode (if controlling PWM directly: 183 instead of 181)
        self.declare_parameter("use_servo_pwm", False)
        self.declare_parameter("servo_open_pwm", 2000.0)
        self.declare_parameter("servo_stop_pwm", 1500.0)

        self.relay_channels_: List[int] = list(
            self.get_parameter("relay_channels").value
        )
        self.default_pulse_duration_: float = float(
            self.get_parameter("pulse_duration").value
        )
        self.mavros_cmd_service_name_: str = str(
            self.get_parameter("mavros_cmd_service").value
        )
        self.relay_on_value_: float = float(
            self.get_parameter("relay_on_value").value
        )
        self.relay_off_value_: float = float(
            self.get_parameter("relay_off_value").value
        )
        self.total_payloads_: int = int(
            self.get_parameter("total_payloads").value
        )
        self.use_servo_pwm_: bool = bool(
            self.get_parameter("use_servo_pwm").value
        )
        self.servo_open_pwm_: float = float(
            self.get_parameter("servo_open_pwm").value
        )
        self.servo_stop_pwm_: float = float(
            self.get_parameter("servo_stop_pwm").value
        )

        # ==========================================
        # Bay State Tracking
        # ==========================================
        # 1-indexed bay IDs: 1 to 5
        self.bay_states_: Dict[int, str] = {
            bay_id: "LOADED" for bay_id in range(1, self.total_payloads_ + 1)
        }
        self.bay_active_timers_: Dict[int, threading.Timer] = {}
        self.lock_ = threading.Lock()

        # ==========================================
        # MAVROS Command Service Client
        # ==========================================
        self.mavros_cmd_client_ = self.create_client(
            CommandLong,
            self.mavros_cmd_service_name_,
            callback_group=self.cb_group,
        )

        # ==========================================
        # Publishers
        # ==========================================
        self.status_pub_ = self.create_publisher(
            String,
            "payload/status",
            10,
        )
        self.kits_remaining_pub_ = self.create_publisher(
            UInt8,
            "payload/kits_remaining",
            10,
        )

        # Periodic status publisher timer (1 Hz)
        self.status_timer_ = self.create_timer(
            1.0,
            self.publish_status,
            callback_group=self.cb_group,
        )

        # ==========================================
        # ROS 2 Services
        # ==========================================
        # 1. Custom interface if available: /payload/drop
        if HAS_CUSTOM_SRV:
            self.drop_srv_ = self.create_service(
                DropPayload,
                "payload/drop",
                self.handle_drop_payload_srv,
                callback_group=self.cb_group,
            )
            self.get_logger().info("Registered custom service: /payload/drop")

        # 2. Sequential drop: /payload/drop_next (std_srvs/srv/Trigger)
        self.drop_next_srv_ = self.create_service(
            Trigger,
            "payload/drop_next",
            self.handle_drop_next_srv,
            callback_group=self.cb_group,
        )

        # 3. Individual bay drop services: /payload/drop_bay_1 ... /payload/drop_bay_5
        self.bay_services_ = []
        for bay_id in range(1, self.total_payloads_ + 1):
            srv = self.create_service(
                Trigger,
                f"/payload/drop_bay_{bay_id}",
                self._make_bay_trigger_callback(bay_id),
                callback_group=self.cb_group,
            )
            self.bay_services_.append(srv)

        # 4. Emergency all-stop: /payload/stop_all
        self.stop_all_srv_ = self.create_service(
            Trigger,
            "/payload/stop_all",
            self.handle_stop_all_srv,
            callback_group=self.cb_group,
        )

        # 5. Reset all bays: /payload/reset
        self.reset_srv_ = self.create_service(
            Trigger,
            "/payload/reset",
            self.handle_reset_srv,
            callback_group=self.cb_group,
        )

        self.get_logger().info(
            "Payload Relay Controller Node initialized for Pixhawk 6C Mini.\n"
            f"  - Configured bays: {self.total_payloads_}\n"
            f"  - Relay channels: {self.relay_channels_}\n"
            f"  - Gate open pulse duration: {self.default_pulse_duration_}s\n"
            f"  - MAVROS command service: {self.mavros_cmd_service_name_}"
        )

        # Initial status publish
        self.publish_status()

    # ==============================================
    # Helper to create callbacks for bay_1..bay_5
    # ==============================================
    def _make_bay_trigger_callback(self, bay_id: int):
        def callback(request: Trigger.Request, response: Trigger.Response):
            success, msg, _ = self.trigger_bay_drop(
                bay_id, duration_sec=self.default_pulse_duration_
            )
            response.success = success
            response.message = msg
            return response

        return callback

    # ==============================================
    # Service Handlers
    # ==============================================

    def handle_drop_payload_srv(self, request, response):
        """Handler for karna_interfaces/srv/DropPayload."""
        bay_id = request.bay_id
        duration = (
            request.duration_sec
            if request.duration_sec > 0.0
            else self.default_pulse_duration_
        )

        if bay_id == 0:
            target_bay = self._get_next_available_bay()
            if target_bay is None:
                response.success = False
                response.message = "All payload bays have already been dropped."
                response.remaining_payloads = self.get_remaining_count()
                return response
            bay_id = target_bay

        success, msg, remaining = self.trigger_bay_drop(
            bay_id, duration_sec=duration
        )
        response.success = success
        response.message = msg
        response.remaining_payloads = remaining
        return response

    def handle_drop_next_srv(
        self, request: Trigger.Request, response: Trigger.Response
    ) -> Trigger.Response:
        """Drops the next available loaded bay sequentially."""
        target_bay = self._get_next_available_bay()
        if target_bay is None:
            response.success = False
            response.message = "All payload bays have already been dropped."
            return response

        success, msg, _ = self.trigger_bay_drop(
            target_bay, duration_sec=self.default_pulse_duration_
        )
        response.success = success
        response.message = msg
        return response

    def handle_stop_all_srv(
        self, request: Trigger.Request, response: Trigger.Response
    ) -> Trigger.Response:
        """Emergency stops all relays immediately."""
        self.get_logger().warn(
            "EMERGENCY STOP requested: De-energizing all relays immediately."
        )
        with self.lock_:
            # Cancel all active timer threads
            for bay_id, timer in list(self.bay_active_timers_.items()):
                timer.cancel()
            self.bay_active_timers_.clear()

            # Set all relays OFF
            for idx, channel in enumerate(self.relay_channels_):
                self._send_relay_command(channel, self.relay_off_value_)
                bay = idx + 1
                if self.bay_states_.get(bay) == "DROPPING":
                    self.bay_states_[bay] = "STOPPED"

        self.publish_status()
        response.success = True
        response.message = "All payload relays set to OFF."
        return response

    def handle_reset_srv(
        self, request: Trigger.Request, response: Trigger.Response
    ) -> Trigger.Response:
        """Resets all payload bays to LOADED status."""
        with self.lock_:
            for bay_id in self.bay_states_:
                self.bay_states_[bay_id] = "LOADED"
            self.get_logger().info("All 5 payload bays have been reset to LOADED.")

        self.publish_status()
        response.success = True
        response.message = f"All {self.total_payloads_} payload bays reset to LOADED."
        return response

    # ==============================================
    # Core Drop Logic
    # ==============================================

    def trigger_bay_drop(
        self, bay_id: int, duration_sec: float
    ) -> tuple[bool, str, int]:
        """
        Triggers a specific bay relay to energize the servo just enough to open
        the gate, then stops it after duration_sec seconds.
        """
        if bay_id < 1 or bay_id > self.total_payloads_:
            err = (
                f"Invalid bay ID {bay_id}. Must be between 1 and {self.total_payloads_}."
            )
            self.get_logger().error(err)
            return False, err, self.get_remaining_count()

        relay_index = bay_id - 1
        if relay_index >= len(self.relay_channels_):
            err = f"No relay channel mapped for bay {bay_id}."
            self.get_logger().error(err)
            return False, err, self.get_remaining_count()

        relay_channel = self.relay_channels_[relay_index]

        with self.lock_:
            current_state = self.bay_states_.get(bay_id, "UNKNOWN")
            if current_state == "DROPPING":
                msg = f"Bay {bay_id} is already in the process of dropping."
                self.get_logger().warn(msg)
                return False, msg, self.get_remaining_count()

            # Mark bay as dropping
            self.bay_states_[bay_id] = "DROPPING"

        self.get_logger().info(
            f"Triggering Bay {bay_id} (Pixhawk Relay Channel {relay_channel}) "
            f"for {duration_sec:.2f}s to open gate..."
        )

        # 1. Energize relay / Trigger servo to open gate
        send_ok = self._send_relay_command(relay_channel, self.relay_on_value_)
        if not send_ok:
            with self.lock_:
                self.bay_states_[bay_id] = "ERROR"
            err = f"Failed to send relay ON command to MAVROS for Bay {bay_id}."
            self.get_logger().error(err)
            return False, err, self.get_remaining_count()

        self.publish_status()

        # 2. Schedule stopping the relay after duration_sec
        timer = threading.Timer(
            duration_sec,
            self._stop_bay_gate,
            args=[bay_id, relay_channel],
        )
        with self.lock_:
            self.bay_active_timers_[bay_id] = timer
        timer.start()

        remaining = self.get_remaining_count()
        success_msg = (
            f"Bay {bay_id} triggered (Relay {relay_channel} ON). "
            f"Will stop servo in {duration_sec:.2f}s."
        )
        return True, success_msg, remaining

    def _stop_bay_gate(self, bay_id: int, relay_channel: int) -> None:
        """
        Called when pulse duration expires: de-energizes relay to stop the servo.
        """
        self.get_logger().info(
            f"Stopping Bay {bay_id} gate (Pixhawk Relay Channel {relay_channel} OFF). Gate open completed."
        )

        # De-energize relay
        self._send_relay_command(relay_channel, self.relay_off_value_)

        with self.lock_:
            self.bay_states_[bay_id] = "DROPPED"
            if bay_id in self.bay_active_timers_:
                del self.bay_active_timers_[bay_id]

        self.publish_status()

    def _send_relay_command(self, channel: int, value: float) -> bool:
        """
        Sends CommandLong to MAVROS via serial port to Pixhawk 6C Mini.
        Uses MAV_CMD_DO_SET_RELAY (181) or MAV_CMD_DO_SET_SERVO (183).
        """
        if not self.mavros_cmd_client_.service_is_ready():
            self.get_logger().warn(
                f"MAVROS command service '{self.mavros_cmd_service_name_}' not ready. "
                "Ensure MAVROS node is running and connected to Pixhawk 6C Mini serial port."
            )
            # We don't crash, attempt call or return False
            if not self.mavros_cmd_client_.wait_for_service(timeout_sec=0.5):
                return False

        req = CommandLong.Request()
        req.broadcast = False
        req.confirmation = 0

        if self.use_servo_pwm_:
            req.command = MAV_CMD_DO_SET_SERVO
            req.param1 = float(channel)
            req.param2 = (
                self.servo_open_pwm_
                if value == self.relay_on_value_
                else self.servo_stop_pwm_
            )
            req.param3 = 0.0
            req.param4 = 0.0
            req.param5 = 0.0
            req.param6 = 0.0
            req.param7 = 0.0
        else:
            req.command = MAV_CMD_DO_SET_RELAY
            req.param1 = float(channel)
            req.param2 = float(value)
            req.param3 = 0.0
            req.param4 = 0.0
            req.param5 = 0.0
            req.param6 = 0.0
            req.param7 = 0.0

        try:
            future = self.mavros_cmd_client_.call_async(req)
            # Non-blocking async check or short wait
            # We log response in a done callback
            def done_callback(f):
                try:
                    res = f.result()
                    if res and res.success:
                        self.get_logger().debug(
                            f"MAVROS command accepted: cmd={req.command}, param1={req.param1}, param2={req.param2}"
                        )
                    else:
                        result_code = res.result if res else "Unknown"
                        self.get_logger().warn(
                            f"MAVROS command returned non-success: result={result_code}"
                        )
                except Exception as exc:
                    self.get_logger().error(f"Error calling MAVROS service: {exc}")

            future.add_done_callback(done_callback)
            return True
        except Exception as exc:
            self.get_logger().error(f"Failed to call MAVROS command service: {exc}")
            return False

    # ==============================================
    # Utility Methods
    # ==============================================

    def _get_next_available_bay(self) -> Optional[int]:
        """Returns the lowest index bay that is still LOADED."""
        with self.lock_:
            for bay_id in range(1, self.total_payloads_ + 1):
                if self.bay_states_.get(bay_id) == "LOADED":
                    return bay_id
        return None

    def get_remaining_count(self) -> int:
        """Returns count of bays that are still LOADED."""
        with self.lock_:
            return sum(
                1
                for state in self.bay_states_.values()
                if state == "LOADED"
            )

    def publish_status(self) -> None:
        """Publishes current status of all 5 bays and remaining count."""
        remaining = self.get_remaining_count()

        # Publish uint8 count for telemetry bridge / mission sync
        count_msg = UInt8()
        count_msg.data = remaining
        self.kits_remaining_pub_.publish(count_msg)

        # Publish rich JSON status
        bays_info = []
        with self.lock_:
            for bay_id in range(1, self.total_payloads_ + 1):
                relay_idx = bay_id - 1
                channel = (
                    self.relay_channels_[relay_idx]
                    if relay_idx < len(self.relay_channels_)
                    else -1
                )
                bays_info.append(
                    {
                        "bay_id": bay_id,
                        "relay_channel": channel,
                        "status": self.bay_states_.get(bay_id, "UNKNOWN"),
                        "is_active": bay_id in self.bay_active_timers_,
                    }
                )

        status_payload = {
            "node": "payload_relay_controller",
            "fcu": "Pixhawk 6C Mini",
            "total_bays": self.total_payloads_,
            "remaining_payloads": remaining,
            "default_pulse_duration": self.default_pulse_duration_,
            "bays": bays_info,
        }

        status_msg = String()
        status_msg.data = json.dumps(status_payload)
        self.status_pub_.publish(status_msg)


def main(args=None):
    rclpy.init(args=args)
    node = PayloadRelayController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

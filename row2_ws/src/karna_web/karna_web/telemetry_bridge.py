#!/usr/bin/env python3

import json

import rclpy
from rclpy.node import Node

from std_msgs.msg import String

from px4_msgs.msg import (
    VehicleGlobalPosition,
    VehicleAttitude,
    VehicleStatus,
    BatteryStatus,
)


class TelemetryBridge(Node):

    def __init__(self):
        super().__init__("telemetry_bridge")

        # ==========================================
        # Frontend publisher
        # ==========================================

        self.telemetry_publisher_ = self.create_publisher(
            String,
            "/web/telemetry",
            10
        )

        # ==========================================
        # PX4 subscriptions
        # ==========================================

        self.global_position_subscriber_ = self.create_subscription(
            VehicleGlobalPosition,
            "/fmu/out/vehicle_global_position",
            self.global_position_callback,
            10
        )

        self.attitude_subscriber_ = self.create_subscription(
            VehicleAttitude,
            "/fmu/out/vehicle_attitude",
            self.attitude_callback,
            10
        )

        self.vehicle_status_subscriber_ = self.create_subscription(
            VehicleStatus,
            "/fmu/out/vehicle_status",
            self.vehicle_status_callback,
            10
        )

        self.battery_subscriber_ = self.create_subscription(
            BatteryStatus,
            "/fmu/out/battery_status",
            self.battery_callback,
            10
        )

        # ==========================================
        # Internal telemetry state
        # ==========================================

        self.latitude_ = 0.0
        self.longitude_ = 0.0
        self.altitude_ = 0.0

        self.roll_ = 0.0
        self.pitch_ = 0.0
        self.yaw_ = 0.0

        self.battery_voltage_ = 0.0
        self.battery_remaining_ = 0.0

        self.armed_ = False
        self.flight_mode_ = "UNKNOWN"

        # ==========================================
        # Frontend publishing frequency
        # ==========================================

        self.timer_ = self.create_timer(
            0.1,
            self.publish_telemetry
        )

        self.get_logger().info(
            "Telemetry Bridge has been started."
        )

    # ==============================================
    # PX4 callbacks
    # ==============================================

    def global_position_callback(
        self,
        msg: VehicleGlobalPosition
    ):

        self.latitude_ = msg.lat
        self.longitude_ = msg.lon
        self.altitude_ = msg.alt

    def attitude_callback(
        self,
        msg: VehicleAttitude
    ):

        # IMPORTANT:
        # PX4 VehicleAttitude uses quaternion representation.
        #
        # We will convert quaternion → roll/pitch/yaw
        # here.

        self.roll_ = 0.0
        self.pitch_ = 0.0
        self.yaw_ = 0.0

    def vehicle_status_callback(
        self,
        msg: VehicleStatus
    ):

        self.armed_ = (
            msg.arming_state
            == VehicleStatus.ARMING_STATE_ARMED
        )

        self.flight_mode_ = str(
            msg.nav_state
        )

    def battery_callback(
        self,
        msg: BatteryStatus
    ):

        self.battery_voltage_ = msg.voltage_v

        self.battery_remaining_ = (
            msg.remaining * 100.0
        )

    # ==============================================
    # Frontend telemetry
    # ==============================================

    def publish_telemetry(self):

        telemetry = {

            "timestamp": (
                self.get_clock()
                .now()
                .nanoseconds
                // 1_000_000
            ),

            "gps": {
                "latitude": self.latitude_,
                "longitude": self.longitude_,
                "altitude": self.altitude_,
            },

            "attitude": {
                "roll": self.roll_,
                "pitch": self.pitch_,
                "yaw": self.yaw_,
            },

            "battery": {
                "voltage": self.battery_voltage_,
                "remaining": self.battery_remaining_,
            },

            "flight": {
                "armed": self.armed_,
                "mode": self.flight_mode_,
            },
        }

        msg = String()

        msg.data = json.dumps(telemetry)

        self.telemetry_publisher_.publish(msg)


def main(args=None):

    try:

        rclpy.init(args=args)

        node = TelemetryBridge()

        rclpy.spin(node)

        node.destroy_node()

        rclpy.shutdown()

    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
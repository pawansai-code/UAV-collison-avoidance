#!/usr/bin/env python3

import json

import rclpy
from rclpy.node import Node

from rclpy.qos import (
    QoSProfile,
    ReliabilityPolicy,
    HistoryPolicy
)

from sensor_msgs.msg import NavSatFix, BatteryState
from std_msgs.msg import String, UInt64
from mavros_msgs.msg import State


class RealTelemetryBridge(Node):

    def __init__(self):
        super().__init__("real_telemetry_bridge")

        # ==========================================
        # Frontend publisher
        # ==========================================

        self.telemetry_publisher_ = self.create_publisher(
            String,
            "web/telemetry",
            10
        )

        # ==========================================
        # MAVROS QoS
        # ==========================================

        # MAVROS sensor/telemetry topics use Best Effort.
        # The default ROS 2 Reliable QoS causes an
        # incompatible QoS warning, so use Best Effort.

        mavros_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )

        # ==========================================
        # MAVROS subscriptions
        # ==========================================

        # ------------------------------------------
        # GPS
        # ------------------------------------------

        self.gps_subscriber_ = self.create_subscription(
            NavSatFix,
            "/mavros/global_position/raw/fix",
            self.gps_callback,
            mavros_qos
        )

        # ------------------------------------------
        # GPS satellites
        # ------------------------------------------

        self.satellites_subscriber_ = self.create_subscription(
            UInt64,
            "/mavros/global_position/raw/satellites",
            self.satellites_callback,
            mavros_qos
        )

        # ------------------------------------------
        # MAVROS state
        # ------------------------------------------

        self.state_subscriber_ = self.create_subscription(
            State,
            "/mavros/state",
            self.state_callback,
            10
        )

        # ------------------------------------------
        # Battery
        # ------------------------------------------

        self.battery_subscriber_ = self.create_subscription(
            BatteryState,
            "/mavros/battery",
            self.battery_callback,
            mavros_qos
        )

        self.kits_remaining_subscriber_ = self.create_subscription(
            UInt8,
            "/payload/kits_remaining",
            self.kits_remaining_callback,
            10
        )

        # ==========================================
        # Internal telemetry state
        # ==========================================

        self.latitude_ = 0.0
        self.longitude_ = 0.0
        self.altitude_ = 0.0
        self.satellites_ = 0

        self.battery_voltage_ = 0.0
        self.battery_remaining_ = 0.0

        self.armed_ = False
        self.flight_mode_ = "UNKNOWN"
        self.connected_ = False
        self.survival_kits_remaining_ = 5

        # ==========================================
        # Publish telemetry at 10 Hz
        # ==========================================

        self.timer_ = self.create_timer(
            0.1,
            self.publish_telemetry
        )

        self.get_logger().info(
            "Real Drone Telemetry Bridge started."
        )

    # ==============================================
    # GPS callback
    # ==============================================

    def gps_callback(self, msg: NavSatFix):

        self.latitude_ = msg.latitude
        self.longitude_ = msg.longitude
        self.altitude_ = msg.altitude

        # Log GPS values in terminal
        self.get_logger().info(
            f"GPS | "
            f"Lat: {self.latitude_:.7f} | "
            f"Lon: {self.longitude_:.7f} | "
            f"Alt: {self.altitude_:.2f} m"
        )

    # ==============================================
    # GPS satellites callback
    # ==============================================

    def satellites_callback(self, msg: UInt64):

        self.satellites_ = msg.data

    # ==============================================
    # MAVROS state callback
    # ==============================================

    def state_callback(self, msg: State):

        self.connected_ = msg.connected
        self.armed_ = msg.armed
        self.flight_mode_ = msg.mode

    # ==============================================
    # Battery callback
    # ==============================================

    def battery_callback(self, msg: BatteryState):

        if msg.voltage >= 0.0:
            self.battery_voltage_ = msg.voltage

        if msg.percentage >= 0.0:
            self.battery_remaining_ = (
                msg.percentage * 100.0
            )

    def kits_remaining_callback(self, msg: UInt8):
        self.survival_kits_remaining_ = int(msg.data)

    # ==============================================
    # Publish normalized telemetry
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
                "satellites": self.satellites_,
            },

            "attitude": {
                "roll": 0.0,
                "pitch": 0.0,
                "yaw": 0.0,
            },

            "battery": {
                "voltage": self.battery_voltage_,
                "remaining": self.battery_remaining_,
            },

            "flight": {
                "armed": self.armed_,
                "mode": self.flight_mode_,
                "connected": self.connected_,
            },

            "survival_kits_remaining": self.survival_kits_remaining_,
        }

        msg = String()

        msg.data = json.dumps(telemetry)

        self.telemetry_publisher_.publish(msg)


def main(args=None):

    rclpy.init(args=args)

    node = RealTelemetryBridge()

    try:

        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:

        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
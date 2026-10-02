#!/usr/bin/env python3


import math

import rclpy
from rclpy.node import Node
from rclpy.qos import (
    QoSProfile,
    ReliabilityPolicy,
    HistoryPolicy
)

from karna_interfaces.msg import DroneTelemetry
from sensor_msgs.msg import NavSatFix, BatteryState, Imu
from mavros_msgs.msg import State
from std_msgs.msg import UInt8


class TelemetryBridge(Node):

    def __init__(self):
        super().__init__("telemetry_bridge")

        # ==========================================
        # Frontend publisher
        # ==========================================

        self.drone_telemetry_publisher_ = self.create_publisher(
            DroneTelemetry,
            "web/telemetry",
            10
        )

        # ==========================================
        # MAVROS QoS
        # ==========================================

        mavros_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )

        # ==========================================
        # MAVROS subscriptions
        # ==========================================

        self.global_position_subscriber_ = self.create_subscription(
            NavSatFix,
            "mavros/global_position/raw/fix",
            self.global_position_callback,
            mavros_qos
        )

        self.attitude_subscriber_ = self.create_subscription(
            Imu,
            "mavros/imu/data",
            self.attitude_callback,
            mavros_qos
        )

        self.vehicle_status_subscriber_ = self.create_subscription(
            State,
            "mavros/state",
            self.vehicle_status_callback,
            10
        )

        self.battery_subscriber_ = self.create_subscription(
            BatteryState,
            "mavros/battery",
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

        self.roll_ = 0.0
        self.pitch_ = 0.0
        self.yaw_ = 0.0

        self.battery_voltage_ = 0.0
        self.battery_remaining_ = 0.0

        self.armed_ = False
        self.flight_mode_ = "UNKNOWN"
        self.connected_ = False
        self.survival_kits_remaining_ = 5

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
    # MAVROS callbacks
    # ==============================================

    def global_position_callback(
        self,
        msg: NavSatFix
    ):

        self.latitude_ = msg.latitude
        self.longitude_ = msg.longitude
        self.altitude_ = msg.altitude

    def attitude_callback(
        self,
        msg: Imu
    ):

        # Convert quaternion (msg.orientation) → roll/pitch/yaw
        q = msg.orientation
        sinr_cosp = 2.0 * (q.w * q.x + q.y * q.z)
        cosr_cosp = 1.0 - 2.0 * (q.x * q.x + q.y * q.y)
        self.roll_ = math.degrees(math.atan2(sinr_cosp, cosr_cosp))

        sinp = 2.0 * (q.w * q.y - q.z * q.x)
        if abs(sinp) >= 1:
            self.pitch_ = math.degrees(math.copysign(math.pi / 2, sinp))
        else:
            self.pitch_ = math.degrees(math.asin(sinp))

        siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
        cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
        self.yaw_ = math.degrees(math.atan2(siny_cosp, cosy_cosp))

    def vehicle_status_callback(
        self,
        msg: State
    ):

        self.armed_ = msg.armed
        self.flight_mode_ = msg.mode
        self.connected_ = msg.connected

    def battery_callback(
        self,
        msg: BatteryState
    ):

        if msg.voltage >= 0.0:
            self.battery_voltage_ = msg.voltage

        if msg.percentage >= 0.0:
            self.battery_remaining_ = msg.percentage * 100.0

    def kits_remaining_callback(self, msg: UInt8):
        self.survival_kits_remaining_ = int(msg.data)

    def publish_telemetry(self):
        # Native DroneTelemetry message
        drone_msg = DroneTelemetry()
        drone_msg.battery_percentage = float(self.battery_remaining_)
        drone_msg.battery_voltage = float(self.battery_voltage_)
        drone_msg.latitude = float(self.latitude_)
        drone_msg.longitude = float(self.longitude_)
        drone_msg.altitude = float(self.altitude_)
        drone_msg.speed_mps = 0.0
        drone_msg.roll = float(self.roll_)
        drone_msg.pitch = float(self.pitch_)
        drone_msg.yaw = float(self.yaw_)
        drone_msg.armed = bool(self.armed_)
        drone_msg.flight_mode = str(self.flight_mode_)
        drone_msg.fcu_connected = True
        drone_msg.survival_kits_remaining = int(self.survival_kits_remaining_)
        drone_msg.current_waypoint_index = 0
        drone_msg.total_waypoints = 0
        drone_msg.telemetry_hz = 10.0

        drone_msg.current_location.latitude = float(self.latitude_)
        drone_msg.current_location.longitude = float(self.longitude_)
        drone_msg.current_location.altitude = float(self.altitude_)

        drone_msg.home_location.latitude = float(self.latitude_)
        drone_msg.home_location.longitude = float(self.longitude_)
        drone_msg.home_location.altitude = 0.0

        self.drone_telemetry_publisher_.publish(drone_msg)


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
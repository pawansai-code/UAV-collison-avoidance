#!/usr/bin/env python3

import math

import rclpy
from rclpy.node import Node

from rclpy.qos import (
    QoSProfile,
    ReliabilityPolicy,
    HistoryPolicy
)

from sensor_msgs.msg import NavSatFix, NavSatStatus, BatteryState, Imu
from mavros_msgs.msg import State, HomePosition, RadioStatus
from mavros_msgs.srv import CommandLong
from std_msgs.msg import UInt64


class SimulatePx4(Node):

    def __init__(self):
        super().__init__("simulate_px4")

        # ==========================================
        # MAVROS QoS
        # ==========================================

        mavros_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )

        # ==========================================
        # Publishers
        # ==========================================

        self.global_position_publisher_ = self.create_publisher(
            NavSatFix,
            "mavros/global_position/raw/fix",
            mavros_qos
        )

        self.home_position_publisher_ = self.create_publisher(
            HomePosition,
            "mavros/home_position/home",
            mavros_qos
        )

        self.satellites_publisher_ = self.create_publisher(
            UInt64,
            "mavros/global_position/raw/satellites",
            mavros_qos
        )

        self.attitude_publisher_ = self.create_publisher(
            Imu,
            "mavros/imu/data",
            mavros_qos
        )

        self.vehicle_status_publisher_ = self.create_publisher(
            State,
            "mavros/state",
            10
        )

        self.battery_publisher_ = self.create_publisher(
            BatteryState,
            "mavros/battery",
            mavros_qos
        )

        self.radio_status_publisher_ = self.create_publisher(
            RadioStatus,
            "mavros/radio_status",
            mavros_qos
        )

        # ==========================================
        # MAVROS Command Service (Mock for Pixhawk)
        # ==========================================

        self.cmd_service_ = self.create_service(
            CommandLong,
            "mavros/cmd/command",
            self.handle_command_long
        )

        # ==========================================
        # Simulation timer
        # ==========================================

        self.timer_ = self.create_timer(
            0.01,  # 100 Hz
            self.simulation_loop
        )

        # ==========================================
        # Simulation state
        # ==========================================

        self.time_ = 0.0

        # Drone identity and Home Location
        self.declare_parameter("drone_id", "")
        drone_param = self.get_parameter("drone_id").get_parameter_value().string_value.lower()
        ns = self.get_namespace().strip("/").lower()
        ident = drone_param if drone_param else ns

        if "2" in ident or "karna_02" in ident or "karna02" in ident:
            self.home_latitude_ = 13.0930049
            self.home_longitude_ = 79.9731699
        else:
            self.home_latitude_ = 13.0930070
            self.home_longitude_ = 79.9730955

        self.home_altitude_ = 0.0

        # Initial GPS location starts at home location
        self.latitude_ = self.home_latitude_
        self.longitude_ = self.home_longitude_
        self.altitude_ = 0.0

        # Attitude
        self.roll_ = 0.0
        self.pitch_ = 0.0
        self.yaw_ = 0.0

        # Battery
        self.battery_voltage_ = 16.8
        self.battery_remaining_ = 100.0

        # Flight state
        self.armed_ = False
        self.flight_mode_ = "HOLD"
        self.connected_ = True

        self.get_logger().info(
            f"Simulate Drone (MAVROS) started for '{ident}' at Home [{self.home_latitude_}, {self.home_longitude_}]."
        )

    # ==========================================
    # Main simulation loop
    # ==========================================

    def simulation_loop(self):

        self.time_ += 0.01

        self.update_simulation()

        self.publish_global_position()

        self.publish_home_position()

        self.publish_satellites()

        self.publish_attitude()

        self.publish_vehicle_status()

        self.publish_battery()

        if int(self.time_ * 100) % 10 == 0:
            self.publish_radio_status()

    def publish_home_position(self):

        msg = HomePosition()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "map"

        msg.geo.latitude = float(self.home_latitude_)
        msg.geo.longitude = float(self.home_longitude_)
        msg.geo.altitude = float(self.home_altitude_)

        self.home_position_publisher_.publish(msg)

    # ==========================================
    # Update simulated drone
    # ==========================================

    def update_simulation(self):

        # --------------------------------------
        # GPS movement
        # --------------------------------------

        self.latitude_ += 0.000001

        self.longitude_ += 0.000001

        self.altitude_ = (
            100.0
            + 5.0 * math.sin(self.time_)
        )

        # --------------------------------------
        # Attitude
        # --------------------------------------

        self.roll_ = (
            0.05 * math.sin(self.time_ * 2.0)
        )

        self.pitch_ = (
            0.03 * math.cos(self.time_ * 1.5)
        )

        self.yaw_ += 0.01

        if self.yaw_ > 2.0 * math.pi:
            self.yaw_ -= 2.0 * math.pi

        # --------------------------------------
        # Battery
        # --------------------------------------

        self.battery_remaining_ -= 0.001

        if self.battery_remaining_ < 0.0:
            self.battery_remaining_ = 100.0

    # ==========================================
    # Global position
    # ==========================================

    def publish_global_position(self):

        msg = NavSatFix()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "geo"

        msg.status.status = NavSatStatus.STATUS_FIX
        msg.status.service = NavSatStatus.SERVICE_GPS

        msg.latitude = float(self.latitude_)
        msg.longitude = float(self.longitude_)
        msg.altitude = float(self.altitude_)

        self.global_position_publisher_.publish(msg)

    # ==========================================
    # Satellites
    # ==========================================

    def publish_satellites(self):

        msg = UInt64()
        msg.data = 14

        self.satellites_publisher_.publish(msg)

    # ==========================================
    # Attitude
    # ==========================================

    def publish_attitude(self):

        msg = Imu()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "base_link"

        # --------------------------------------
        # Euler angles → quaternion
        # --------------------------------------

        quaternion = self.euler_to_quaternion(
            self.roll_,
            self.pitch_,
            self.yaw_
        )

        msg.orientation.w = float(quaternion[0])
        msg.orientation.x = float(quaternion[1])
        msg.orientation.y = float(quaternion[2])
        msg.orientation.z = float(quaternion[3])

        self.attitude_publisher_.publish(msg)

    # ==========================================
    # Vehicle status
    # ==========================================

    def publish_vehicle_status(self):

        msg = State()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.connected = self.connected_
        msg.armed = bool(self.armed_)
        msg.guided = True
        msg.mode = self.flight_mode_

        self.vehicle_status_publisher_.publish(msg)

    # ==========================================
    # Battery
    # ==========================================

    def publish_battery(self):

        msg = BatteryState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.voltage = float(self.battery_voltage_)
        msg.percentage = float(
            self.battery_remaining_ / 100.0
        )
        msg.present = True

        self.battery_publisher_.publish(msg)

    # ==========================================
    # Radio status
    # ==========================================

    def publish_radio_status(self):

        msg = RadioStatus()
        msg.header.stamp = self.get_clock().now().to_msg()
        t = self.time_
        msg.rssi = int(68 + 4 * math.sin(t * 0.5))
        msg.remrssi = int(66 + 3 * math.cos(t * 0.4))
        msg.noise = int(25 + 2 * math.sin(t * 0.2))
        msg.remnoise = int(26 + 1 * math.cos(t * 0.3))
        msg.txbuf = 98
        msg.rxerrors = int(self.time_ * 0.05)
        msg.fixed = int(self.time_ * 0.2)
        msg.rssi_dbm = -62.0 + 3.0 * math.sin(t * 0.5)
        msg.remrssi_dbm = -65.0 + 2.5 * math.cos(t * 0.4)

        self.radio_status_publisher_.publish(msg)

    # ==========================================
    # Timestamp
    # ==========================================

    def get_timestamp(self):

        return (
            self.get_clock()
            .now()
            .nanoseconds // 1_000
        )

    # ==========================================
    # Euler → Quaternion
    # ==========================================

    def euler_to_quaternion(
        self,
        roll,
        pitch,
        yaw
    ):

        cr = math.cos(roll * 0.5)
        sr = math.sin(roll * 0.5)

        cp = math.cos(pitch * 0.5)
        sp = math.sin(pitch * 0.5)

        cy = math.cos(yaw * 0.5)
        sy = math.sin(yaw * 0.5)

        qw = (
            cr * cp * cy
            + sr * sp * sy
        )

        qx = (
            sr * cp * cy
            - cr * sp * sy
        )

        qy = (
            cr * sp * cy
            + sr * cp * sy
        )

        qz = (
            cr * cp * sy
            - sr * sp * cy
        )

        return [
            qw,
            qx,
            qy,
            qz
        ]

    # ==========================================
    # Command Service Handler
    # ==========================================

    def handle_command_long(self, request: CommandLong.Request, response: CommandLong.Response) -> CommandLong.Response:
        if request.command == 181:  # MAV_CMD_DO_SET_RELAY
            relay_num = int(request.param1)
            state_str = "ON (Active)" if request.param2 > 0.5 else "OFF (Stopped)"
            self.get_logger().info(
                f"[Simulated Pixhawk 6C Mini] MAV_CMD_DO_SET_RELAY: Relay {relay_num} -> {state_str}"
            )
            response.success = True
            response.result = 0  # MAV_RESULT_ACCEPTED
        elif request.command == 183:  # MAV_CMD_DO_SET_SERVO
            servo_num = int(request.param1)
            pwm_val = request.param2
            self.get_logger().info(
                f"[Simulated Pixhawk 6C Mini] MAV_CMD_DO_SET_SERVO: Channel {servo_num} -> PWM {pwm_val}"
            )
            response.success = True
            response.result = 0
        else:
            self.get_logger().info(
                f"[Simulated Pixhawk 6C Mini] CommandLong cmd={request.command}"
            )
            response.success = True
            response.result = 0

        return response


def main(args=None):

    try:

        rclpy.init(args=args)

        node = SimulatePx4()

        rclpy.spin(node)

        node.destroy_node()

        rclpy.shutdown()

    except KeyboardInterrupt:

        print()


if __name__ == "__main__":
    main()
#!/usr/bin/env python3

import math

import rclpy
from rclpy.node import Node

from px4_msgs.msg import (
    VehicleGlobalPosition,
    VehicleAttitude,
    VehicleStatus,
    BatteryStatus,
)


class SimulateDrone(Node):

    def __init__(self):
        super().__init__("simulate_drone")

        # ==========================================
        # Publishers
        # ==========================================

        self.global_position_publisher_ = self.create_publisher(
            VehicleGlobalPosition,
            "/fmu/out/vehicle_global_position",
            10
        )

        self.attitude_publisher_ = self.create_publisher(
            VehicleAttitude,
            "/fmu/out/vehicle_attitude",
            10
        )

        self.vehicle_status_publisher_ = self.create_publisher(
            VehicleStatus,
            "/fmu/out/vehicle_status",
            10
        )

        self.battery_publisher_ = self.create_publisher(
            BatteryStatus,
            "/fmu/out/battery_status",
            10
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

        # GPS
        self.latitude_ = 13.0827
        self.longitude_ = 80.2707
        self.altitude_ = 100.0

        # Attitude
        self.roll_ = 0.0
        self.pitch_ = 0.0
        self.yaw_ = 0.0

        # Battery
        self.battery_voltage_ = 16.8
        self.battery_remaining_ = 100.0

        # Flight state
        self.armed_ = False
        self.nav_state_ = (
            VehicleStatus.NAVIGATION_STATE_MAX
        )

        self.get_logger().info(
            "Simulate Drone has been started."
        )

    # ==========================================
    # Main simulation loop
    # ==========================================

    def simulation_loop(self):

        self.time_ += 0.01

        self.update_simulation()

        self.publish_global_position()

        self.publish_attitude()

        self.publish_vehicle_status()

        self.publish_battery()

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

        msg = VehicleGlobalPosition()

        msg.timestamp = self.get_timestamp()

        msg.lat = self.latitude_

        msg.lon = self.longitude_

        msg.alt = self.altitude_

        self.global_position_publisher_.publish(msg)

    # ==========================================
    # Attitude
    # ==========================================

    def publish_attitude(self):

        msg = VehicleAttitude()

        msg.timestamp = self.get_timestamp()

        # --------------------------------------
        # Euler angles → quaternion
        # --------------------------------------

        quaternion = self.euler_to_quaternion(
            self.roll_,
            self.pitch_,
            self.yaw_
        )

        msg.q = quaternion

        self.attitude_publisher_.publish(msg)

    # ==========================================
    # Vehicle status
    # ==========================================

    def publish_vehicle_status(self):

        msg = VehicleStatus()

        msg.timestamp = self.get_timestamp()

        if self.armed_:

            msg.arming_state = (
                VehicleStatus.ARMING_STATE_ARMED
            )

        else:

            msg.arming_state = (
                VehicleStatus.ARMING_STATE_DISARMED
            )

        msg.nav_state = self.nav_state_

        self.vehicle_status_publisher_.publish(msg)

    # ==========================================
    # Battery
    # ==========================================

    def publish_battery(self):

        msg = BatteryStatus()

        msg.timestamp = self.get_timestamp()

        msg.voltage_v = self.battery_voltage_

        msg.remaining = (
            self.battery_remaining_ / 100.0
        )

        self.battery_publisher_.publish(msg)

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


def main(args=None):

    try:

        rclpy.init(args=args)

        node = SimulateDrone()

        rclpy.spin(node)

        node.destroy_node()

        rclpy.shutdown()

    except KeyboardInterrupt:

        print()


if __name__ == "__main__":
    main()
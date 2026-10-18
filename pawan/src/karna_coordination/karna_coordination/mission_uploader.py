"""
RudraYantramanav NIDAR Drone Software System
Package: karna_coordination
Module: mission_uploader

Autonomous multi-UAV mission uploader.
Uses consolidated mission_planner to synthesize mathematically synchronized,
intersecting search paths and upload them directly to PX4 SITL via MAVROS.
"""

import math
import time
from typing import Dict, Tuple

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import NavSatFix
from mavros_msgs.srv import WaypointPush, WaypointClear
from karna_coordination.mission_planner import (
    generate_intersecting_trajectories,
    upload_mission,
)


class MissionUploader(Node):
    """Autonomous mission generation and upload node."""

    def __init__(self):
        super().__init__('mission_uploader')

        self.declare_parameter('drones', ['karna_01', 'karna_02'])
        self.declare_parameter('altitude_meters', 10.0)
        self.declare_parameter('intersection_distance_meters', 40.0)
        self.declare_parameter('speed_mps', 1.0)

        self.drone_names = [str(d).lower().strip() for d in self.get_parameter('drones').value]
        self.altitude = float(self.get_parameter('altitude_meters').value)
        self.intersect_dist = float(self.get_parameter('intersection_distance_meters').value)
        self.speed_mps = float(self.get_parameter('speed_mps').value)

        self.gps_positions: Dict[str, Tuple[float, float]] = {}
        self.clear_clients = {}
        self.push_clients = {}

        for drone in self.drone_names:
            self.clear_clients[drone] = self.create_client(
                WaypointClear, f'/{drone}/mavros/mission/clear'
            )
            self.push_clients[drone] = self.create_client(
                WaypointPush, f'/{drone}/mavros/mission/push'
            )
            self.create_subscription(
                NavSatFix,
                f'/{drone}/mavros/global_position/global',
                lambda msg, d=drone: self.gps_callback(msg, d),
                qos_profile_sensor_data
            )

        self.get_logger().info("Mission Uploader initialized. Awaiting GPS telemetry from drones...")

    def gps_callback(self, msg: NavSatFix, drone_name: str):
        if drone_name not in self.gps_positions:
            if not math.isnan(msg.latitude) and not math.isnan(msg.longitude):
                if not (msg.latitude == 0.0 and msg.longitude == 0.0):
                    self.gps_positions[drone_name] = (msg.latitude, msg.longitude)
                    self.get_logger().info(
                        f"[{drone_name}] GPS Locked: lat={msg.latitude:.6f}, lon={msg.longitude:.6f}"
                    )

    def generate_and_upload(self) -> bool:
        """Wait for GPS lock, synthesize trajectories, and upload to PX4 flight memory."""
        start_t = time.time()
        while len(self.gps_positions) < len(self.drone_names):
            rclpy.spin_once(self, timeout_sec=0.2)
            if time.time() - start_t > 10.0:
                self.get_logger().warn(
                    "Timeout waiting for GPS telemetry. Using default PX4 SITL Zurich Irchel coordinates."
                )
                irchel_lat = 47.397742
                irchel_lon = 8.545594
                for d in self.drone_names:
                    if d not in self.gps_positions:
                        self.gps_positions[d] = (irchel_lat, irchel_lon)
                break

        d1, d2 = self.drone_names[0], self.drone_names[1]
        lat1, lon1 = self.gps_positions[d1]
        lat2, lon2 = self.gps_positions[d2]

        wps1, wps2 = generate_intersecting_trajectories(
            lat1, lon1, lat2, lon2,
            altitude=self.altitude,
            intersection_distance=self.intersect_dist,
            speed_mps=self.speed_mps
        )

        self.get_logger().info(f"Uploading autonomous intersecting mission to [{d1}]...")
        ok1 = upload_mission(self, self.clear_clients[d1], self.push_clients[d1], d1, wps1)

        self.get_logger().info(f"Uploading autonomous intersecting mission to [{d2}]...")
        ok2 = upload_mission(self, self.clear_clients[d2], self.push_clients[d2], d2, wps2)

        if ok1 and ok2:
            self.get_logger().info("==================================================")
            self.get_logger().info("ALL MISSIONS UPLOADED AUTONOMOUSLY WITH ZERO ERRORS!")
            self.get_logger().info(f"Both drones will intersect at altitude {self.altitude:.1f}m.")
            self.get_logger().info("==================================================")
            return True
        else:
            self.get_logger().error("Mission upload failed for one or more drones.")
            return False


def main(args=None):
    rclpy.init(args=args)
    node = MissionUploader()
    try:
        node.generate_and_upload()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

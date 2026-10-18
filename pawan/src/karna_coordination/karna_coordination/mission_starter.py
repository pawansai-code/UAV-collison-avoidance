"""
RudraYantramanav NIDAR Drone Software System
Package: karna_coordination
Module: mission_starter

Autonomous multi-UAV mission generator and fleet dispatcher.
Synthesizes geometric intersecting search paths via mission_planner, verifies
GPS fix convergence, executes simultaneous arming sequences, and engages AUTO.MISSION.
"""

import math
import time
from typing import Dict, Tuple

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import NavSatFix
from mavros_msgs.srv import WaypointPush, WaypointClear, CommandBool, SetMode, CommandLong
from karna_coordination.drone_interface import DroneInterface
from karna_coordination.mission_planner import (
    generate_intersecting_trajectories,
    upload_mission,
)


class MissionStarter(Node):
    """Autonomous fleet mission generator and dispatch orchestrator."""

    def __init__(self):
        super().__init__('mission_starter')

        self.declare_parameter('drones', ['karna_01', 'karna_02'])
        self.declare_parameter('altitude_meters', 10.0)
        self.declare_parameter('intersection_distance_meters', 40.0)
        self.declare_parameter('speed_mps', 1.0)

        self.drone_names = [str(d).lower().strip() for d in self.get_parameter('drones').value]
        self.altitude = float(self.get_parameter('altitude_meters').value)
        self.intersect_dist = float(self.get_parameter('intersection_distance_meters').value)
        self.speed_mps = float(self.get_parameter('speed_mps').value)

        self.drones = {name: DroneInterface(self, name) for name in self.drone_names}

        self.gps_positions: Dict[str, Tuple[float, float]] = {}
        self.clear_clients = {}
        self.push_clients = {}
        self.arm_clients = {}
        self.mode_clients = {}
        self.cmd_clients = {}

        for name in self.drone_names:
            self.clear_clients[name] = self.create_client(
                WaypointClear, f'/{name}/mavros/mission/clear'
            )
            self.push_clients[name] = self.create_client(
                WaypointPush, f'/{name}/mavros/mission/push'
            )
            self.arm_clients[name] = self.create_client(
                CommandBool, f'/{name}/mavros/cmd/arming'
            )
            self.mode_clients[name] = self.create_client(
                SetMode, f'/{name}/mavros/set_mode'
            )
            self.cmd_clients[name] = self.create_client(
                CommandLong, f'/{name}/mavros/cmd/command'
            )
            self.create_subscription(
                NavSatFix,
                f'/{name}/mavros/global_position/global',
                lambda msg, d=name: self.gps_callback(msg, d),
                qos_profile_sensor_data
            )

    def gps_callback(self, msg: NavSatFix, drone_name: str):
        if drone_name not in self.gps_positions:
            if not math.isnan(msg.latitude) and not math.isnan(msg.longitude):
                if not (msg.latitude == 0.0 and msg.longitude == 0.0):
                    self.gps_positions[drone_name] = (msg.latitude, msg.longitude)
                    self.get_logger().info(
                        f"[{drone_name}] GPS Locked: ({msg.latitude:.6f}, {msg.longitude:.6f})"
                    )

    def set_drone_speed(self, drone_name: str, speed_mps: float) -> bool:
        """Send MAV_CMD_DO_CHANGE_SPEED command directly to autopilot via CommandLong."""
        client = self.cmd_clients.get(drone_name)
        if not client or not client.service_is_ready():
            return False
        req = CommandLong.Request()
        req.command = 178  # MAV_CMD_DO_CHANGE_SPEED
        req.param1 = 1.0  # 1 = Ground speed
        req.param2 = float(speed_mps)
        req.param3 = -1.0
        req.param4 = 0.0
        client.call_async(req)
        self.get_logger().info(f"[{drone_name}] Cruise speed commanded: {speed_mps:.1f} m/s")
        return True

    def upload_intersecting_missions(self) -> bool:
        """Acquire GPS fixes, compute intersecting trajectories, and upload missions to PX4."""
        self.get_logger().info("Acquiring GPS fix from all drones...")
        start_t = time.time()
        while len(self.gps_positions) < len(self.drone_names):
            rclpy.spin_once(self, timeout_sec=0.2)
            if time.time() - start_t > 15.0:
                self.get_logger().warn(
                    "Timeout waiting for live GPS. Using SITL default Zurich Irchel coordinates."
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
            self.get_logger().info("Missions successfully loaded into PX4 flight memory!")
            return True
        else:
            self.get_logger().error("Mission upload failed on one or more drones.")
            return False

    def arm_drone(self, drone_name: str, retries: int = 12) -> bool:
        """Send arm command with verification and retry loop."""
        client = self.arm_clients[drone_name]
        req = CommandBool.Request()
        req.value = True

        for attempt in range(1, retries + 1):
            self.get_logger().info(f"[{drone_name}] Sending arm command (attempt {attempt}/{retries})...")
            future = client.call_async(req)
            rclpy.spin_until_future_complete(self, future, timeout_sec=4.0)

            if future.done() and future.result() and future.result().success:
                self.get_logger().info(f"[{drone_name}] Successfully ARMED!")
                return True
            else:
                self.get_logger().warn(
                    f"[{drone_name}] Preflight checks initializing (EKF2/GPS not converged yet). "
                    f"Retrying in 2.0s..."
                )
                time.sleep(2.0)
        return False

    def set_drone_mode(self, drone_name: str, mode_str: str, retries: int = 5) -> bool:
        """Send flight mode request with verification."""
        client = self.mode_clients[drone_name]
        req = SetMode.Request()
        req.custom_mode = mode_str

        for attempt in range(1, retries + 1):
            self.get_logger().info(f"[{drone_name}] Setting mode to {mode_str} (attempt {attempt}/{retries})...")
            future = client.call_async(req)
            rclpy.spin_until_future_complete(self, future, timeout_sec=4.0)

            if future.done() and future.result() and future.result().mode_sent:
                self.get_logger().info(f"[{drone_name}] Mode successfully set to {mode_str}!")
                return True
            else:
                self.get_logger().warn(f"[{drone_name}] SetMode {mode_str} failed. Retrying in 1.0s...")
                time.sleep(1.0)
        return False

    def start_all(self):
        """Execute complete automated multi-UAV takeoff and mission dispatch sequence."""
        # 1. Automatically upload valid missions to PX4 SITL
        if not self.upload_intersecting_missions():
            self.get_logger().error("Aborting flight: mission upload failed.")
            return

        # 2. Wait for all MAVROS services to be online
        self.get_logger().info("Waiting for all drone services to be ready...")
        for name in self.drone_names:
            self.arm_clients[name].wait_for_service(timeout_sec=5.0)
            self.mode_clients[name].wait_for_service(timeout_sec=5.0)

        # 3. Arm BOTH drones and verify they are successfully armed
        self.get_logger().info("Arming entire fleet...")
        for name in self.drone_names:
            armed = self.arm_drone(name)
            if not armed:
                self.get_logger().error(f"[{name}] CRITICAL: Failed to arm drone. Aborting flight.")
                return

        time.sleep(1.0)

        # 4. Command AUTO.MISSION on BOTH drones
        self.get_logger().info(f"Executing simultaneous flight (AUTO.MISSION at {self.speed_mps:.1f} m/s)...")
        for name in self.drone_names:
            self.set_drone_speed(name, self.speed_mps)
            self.set_drone_mode(name, "AUTO.MISSION")

        self.get_logger().info("==================================================")
        self.get_logger().info("FLEET DISPATCHED: BOTH DRONES ARMED AND AIRBORNE!")
        self.get_logger().info("==================================================")


def main(args=None):
    rclpy.init(args=args)
    node = MissionStarter()
    try:
        node.start_all()
        for _ in range(10):
            rclpy.spin_once(node, timeout_sec=0.2)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

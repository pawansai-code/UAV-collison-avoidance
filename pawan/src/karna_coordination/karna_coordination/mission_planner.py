"""
RudraYantramanav NIDAR Drone Software System
Package: karna_coordination
Module: mission_planner

Consolidated trajectory generation and MAVROS waypoint upload utilities for multi-UAV
search-and-rescue deconfliction scenarios. Eliminates duplication between mission_starter
and mission_uploader.
"""

import math
from typing import List, Tuple
import rclpy
from rclpy.node import Node
from mavros_msgs.msg import Waypoint
from mavros_msgs.srv import WaypointPush, WaypointClear
from karna_coordination.math_utils import xy_to_lat_lon


def create_waypoint(
    command: int,
    lat: float,
    lon: float,
    alt: float,
    is_current: bool = False,
    autocontinue: bool = True
) -> Waypoint:
    """Create a MAVROS Waypoint message in FRAME_GLOBAL_REL_ALT.

    Args:
        command: MAV_CMD command ID (e.g. 16 for WAYPOINT, 22 for TAKEOFF).
        lat: Latitude in degrees.
        lon: Longitude in degrees.
        alt: Target altitude above home in meters.
        is_current: True if this is the active starting waypoint.
        autocontinue: True to proceed to next waypoint upon acceptance.

    Returns:
        Configured mavros_msgs/Waypoint message.
    """
    wp = Waypoint()
    wp.frame = Waypoint.FRAME_GLOBAL_REL_ALT  # Frame 3: Relative to home altitude
    wp.command = int(command)
    wp.is_current = bool(is_current)
    wp.autocontinue = bool(autocontinue)
    wp.param1 = 0.0  # Hold time (or min pitch for takeoff)
    wp.param2 = 0.0 if command == 22 else 2.0  # Takeoff param2 is 0.0, Waypoint param2 is acceptance radius
    wp.param3 = 0.0
    wp.param4 = float('nan')  # Desired yaw (NaN = face waypoint)
    wp.x_lat = float(lat)
    wp.y_long = float(lon)
    wp.z_alt = float(alt)
    return wp


def create_speed_waypoint(speed_mps: float) -> Waypoint:
    """Create a MAV_CMD_DO_CHANGE_SPEED mission item to configure cruise speed.

    Args:
        speed_mps: Target groundspeed in meters per second.

    Returns:
        Configured mavros_msgs/Waypoint speed command.
    """
    wp = Waypoint()
    wp.frame = Waypoint.FRAME_MISSION
    wp.command = 178  # MAV_CMD_DO_CHANGE_SPEED
    wp.is_current = False
    wp.autocontinue = True
    wp.param1 = 1.0  # 1 = Ground speed
    wp.param2 = float(speed_mps)  # Target groundspeed in m/s
    wp.param3 = -1.0  # Throttle (-1 = unchanged)
    wp.param4 = 0.0  # 0 = Absolute speed
    wp.x_lat = 0.0
    wp.y_long = 0.0
    wp.z_alt = 0.0
    return wp


def generate_intersecting_trajectories(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
    altitude: float = 10.0,
    intersection_distance: float = 40.0,
    speed_mps: float = 1.0
) -> Tuple[List[Waypoint], List[Waypoint]]:
    """Synthesize mathematically intersecting flight paths for two UAVs.

    Calculates geometric waypoints where both aircraft trajectories converge at a
    perpendicular crossing point equidistant from their launch positions.

    Args:
        lat1: Home latitude of UAV 1.
        lon1: Home longitude of UAV 1.
        lat2: Home latitude of UAV 2.
        lon2: Home longitude of UAV 2.
        altitude: Target flight altitude in meters.
        intersection_distance: Distance from start to intersection along primary axis.
        speed_mps: Commanded mission groundspeed in m/s.

    Returns:
        Tuple of (waypoints_uav1, waypoints_uav2).
    """
    dy = (lat2 - lat1) * 111139.0
    dx = (lon2 - lon1) * 111139.0 * math.cos(math.radians(lat1))
    initial_separation = math.hypot(dx, dy)
    D = intersection_distance

    if initial_separation < 10.0:
        # Close launch pads: Drone 1 flies North, Drone 2 cuts across East-to-West
        dest1_lat, dest1_lon = xy_to_lat_lon(lat1, lon1, dx_east=0.0, dy_north=2 * D)
        wp2_mid_lat, wp2_mid_lon = xy_to_lat_lon(lat2, lon2, dx_east=20.0, dy_north=10.0)
        wp2_dest_lat, wp2_dest_lon = xy_to_lat_lon(lat2, lon2, dx_east=-25.0, dy_north=35.0)

        wps_d1 = [
            create_waypoint(22, lat1, lon1, altitude, is_current=True),
            create_speed_waypoint(speed_mps),
            create_waypoint(16, dest1_lat, dest1_lon, altitude, is_current=False),
        ]
        wps_d2 = [
            create_waypoint(22, lat2, lon2, altitude, is_current=True),
            create_speed_waypoint(speed_mps),
            create_waypoint(16, wp2_mid_lat, wp2_mid_lon, altitude, is_current=False),
            create_waypoint(16, wp2_dest_lat, wp2_dest_lon, altitude, is_current=False),
        ]
    else:
        # Standard SITL setup: Drone 1 flies North, Drone 2 flies West from (40, 40)
        dest1_lat, dest1_lon = xy_to_lat_lon(lat1, lon1, dx_east=0.0, dy_north=2 * D)
        dest2_lat, dest2_lon = xy_to_lat_lon(lat2, lon2, dx_east=-2 * D, dy_north=0.0)

        wps_d1 = [
            create_waypoint(22, lat1, lon1, altitude, is_current=True),
            create_speed_waypoint(speed_mps),
            create_waypoint(16, dest1_lat, dest1_lon, altitude, is_current=False),
        ]
        wps_d2 = [
            create_waypoint(22, lat2, lon2, altitude, is_current=True),
            create_speed_waypoint(speed_mps),
            create_waypoint(16, dest2_lat, dest2_lon, altitude, is_current=False),
        ]

    return wps_d1, wps_d2


def upload_mission(
    node: Node,
    clear_client,
    push_client,
    drone_name: str,
    waypoints: List[Waypoint],
    timeout_sec: float = 5.0
) -> bool:
    """Clear existing mission and push new waypoints to PX4 onboard memory via MAVROS.

    Args:
        node: Calling ROS 2 node context.
        clear_client: ROS 2 service client for /mavros/mission/clear.
        push_client: ROS 2 service client for /mavros/mission/push.
        drone_name: Identifier for logging.
        waypoints: List of Waypoint objects to upload.
        timeout_sec: Service timeout in seconds.

    Returns:
        True if waypoints were successfully cleared and uploaded, False otherwise.
    """
    if not clear_client.wait_for_service(timeout_sec=timeout_sec):
        node.get_logger().error(f"[{drone_name}] WaypointClear service not available!")
        return False

    future_clear = clear_client.call_async(WaypointClear.Request())
    rclpy.spin_until_future_complete(node, future_clear, timeout_sec=timeout_sec)

    if not push_client.wait_for_service(timeout_sec=timeout_sec):
        node.get_logger().error(f"[{drone_name}] WaypointPush service not available!")
        return False

    req_push = WaypointPush.Request()
    req_push.start_index = 0
    req_push.waypoints = waypoints

    future_push = push_client.call_async(req_push)
    rclpy.spin_until_future_complete(node, future_push, timeout_sec=timeout_sec)

    if not future_push.done():
        node.get_logger().error(f"[{drone_name}] WaypointPush timed out.")
        return False

    res = future_push.result()
    if res and res.success:
        node.get_logger().info(f"[{drone_name}] Successfully uploaded {len(waypoints)} waypoints!")
        return True
    else:
        node.get_logger().error(f"[{drone_name}] Failed to upload waypoints to autopilot!")
        return False

#!/usr/bin/env python3

import math
from typing import List, Tuple

import rclpy
from rclpy.node import Node

from karna_interfaces.msg import (
    Boundary,
    GeoPoint,
    Waypoint,
    DroneMissionPlan,
)
from karna_interfaces.srv import PlanFleetMission

from karna_geospatial import split_boundary, generate_survey


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate approximate distance in meters between two lat/lon coordinates."""
    r = 6371000.0  # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return r * c


class PlanFleetMissionServerNode(Node):
    """
    ROS 2 Service Server for autonomous multi-drone fleet mission planning.
    Receives overall KML boundary and active drones, then:
    1. Splits the polygon boundary into balanced drone partitions.
    2. Generates survey lawnmower waypoints for each partition.
    3. Evaluates ingress proximity (head vs. tail) and reverses waypoints if needed.
    4. Packages ready-to-execute DroneMissionPlan objects.
    """

    def __init__(self):
        super().__init__("plan_fleet_mission_server")

        self.declare_parameter("altitude", 8.0)
        self.declare_parameter("fov", 22.0)
        self.declare_parameter("overlap", 0.20)

        self.altitude_ = self.get_parameter("altitude").get_parameter_value().double_value
        self.fov_ = self.get_parameter("fov").get_parameter_value().double_value
        self.overlap_ = self.get_parameter("overlap").get_parameter_value().double_value

        self.service_ = self.create_service(
            PlanFleetMission,
            "plan_fleet_mission",
            self.plan_fleet_mission_callback,
        )

        self.get_logger().info("Plan Fleet Mission Server has been started.")

    def plan_fleet_mission_callback(self, request, response):
        self.get_logger().info(
            f"Received plan_fleet_mission request: {len(request.boundary)} boundary points, "
            f"{len(request.drones)} drones."
        )

        if len(request.boundary) < 3:
            response.success = False
            response.message = "Boundary must contain at least 3 points."
            return response

        if len(request.drones) == 0:
            response.success = False
            response.message = "At least one drone must be specified."
            return response

        try:
            # 1. Convert input boundary to List[Tuple[float, float]] (lat, lon)
            boundary_points: List[Tuple[float, float]] = [
                (point.latitude, point.longitude) for point in request.boundary
            ]

            drone_count = len(request.drones)

            # 2. Partition boundary into regions (one per drone)
            drone_partitions = split_boundary(
                drone_count=drone_count,
                boundary=boundary_points,
            )

            # -------------------------------------------------------------
            # TODO (Future Non-Crossing Collision Avoidance Extension):
            # Currently pairs Drone i with Partition i. For complex swarm
            # configurations:
            # 1. Permute all (drone, partition) assignment pairs.
            # 2. Check 2D line segment intersection between transit vectors
            #    (drone.current_location -> partition.entry_point).
            # 3. Discard intersecting permutations to eliminate mid-air crossing.
            # 4. Choose permutation that minimizes total ingress distance.
            # -------------------------------------------------------------

            response.drone_plans = []

            for i, drone in enumerate(request.drones):
                partition = drone_partitions[i] if i < len(drone_partitions) else drone_partitions[-1]

                # Convert partition to Boundary ROS message
                boundary_msg = Boundary()
                for lat, lon in partition:
                    p = GeoPoint()
                    p.latitude = lat
                    p.longitude = lon
                    boundary_msg.points.append(p)

                # 3. Generate lawnmower survey waypoints
                survey_wps = generate_survey(
                    boundary=partition,
                    altitude=self.altitude_,
                    fov=self.fov_,
                    overlap=self.overlap_,
                )

                # 4. Head vs. Tail Waypoint Entry Direction
                # If the drone's start location is closer to the tail (last waypoint),
                # reverse the waypoints list to avoid flying over the entire partition first.
                if len(survey_wps) >= 2:
                    d_head = haversine_distance(
                        drone.current_location.latitude,
                        drone.current_location.longitude,
                        survey_wps[0].latitude,
                        survey_wps[0].longitude,
                    )
                    d_tail = haversine_distance(
                        drone.current_location.latitude,
                        drone.current_location.longitude,
                        survey_wps[-1].latitude,
                        survey_wps[-1].longitude,
                    )

                    if d_tail < d_head:
                        self.get_logger().info(
                            f"Drone '{drone.id}': Tail entry is closer ({d_tail:.1f}m < {d_head:.1f}m). "
                            "Reversing survey waypoints."
                        )
                        survey_wps.reverse()

                # Convert to Waypoint ROS messages
                waypoint_msgs: List[Waypoint] = []
                for wp in survey_wps:
                    w = Waypoint()
                    w.latitude = wp.latitude
                    w.longitude = wp.longitude
                    w.altitude = wp.altitude
                    waypoint_msgs.append(w)

                # 5. Assemble unified DroneMissionPlan
                plan = DroneMissionPlan()
                plan.drone_id = drone.id
                plan.drone_namespace = f"/{drone.id.lstrip('/')}"
                plan.boundary = boundary_msg
                plan.waypoints = waypoint_msgs
                plan.home_location = drone.base_location

                response.drone_plans.append(plan)

            response.success = True
            response.message = f"Successfully generated mission plans for {len(response.drone_plans)} drones."
            self.get_logger().info(response.message)

        except Exception as e:
            self.get_logger().error(f"Failed to plan fleet mission: {e}")
            response.success = False
            response.message = f"Mission planning failed: {e}"

        return response


def main(args=None):
    rclpy.init(args=args)
    node = PlanFleetMissionServerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

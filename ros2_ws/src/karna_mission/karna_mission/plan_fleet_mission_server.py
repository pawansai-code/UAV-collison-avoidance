#!/usr/bin/env python3

import traceback
from typing import List

import rclpy
from rclpy.node import Node

from karna_interfaces.msg import (
    Boundary,
    GeoPoint,
    Waypoint as WaypointMsg,
    DroneMissionPlan,
)
from karna_interfaces.srv import PlanFleetMission

from karna_geospatial import (
    Drone as GeoDrone,
    LatLon,
    Waypoint as GeoWaypoint,
    generate_survey,
    haversine_distance,
    split_boundary,
)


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

    def plan_fleet_mission_callback(
        self, request: PlanFleetMission.Request, response: PlanFleetMission.Response
    ):
        self.get_logger().info(
            f"Received plan_fleet_mission request: {len(request.boundary)} boundary points, "
            f"{len(request.drones)} drones."
        )

        if len(request.boundary) < 3:
            response.success = False
            response.message = f"Boundary must contain at least 3 points, got {len(request.boundary)}."
            self.get_logger().warn(response.message)
            return response

        if len(request.drones) == 0:
            response.success = False
            response.message = "At least one drone must be specified."
            self.get_logger().warn(response.message)
            return response

        # Determine effective planning FOV: if request specifies fov > 0.0, use it; otherwise fallback to configured parameter
        req_fov = getattr(request, "fov", 0.0)
        planning_fov = float(req_fov) if req_fov > 0.0 else self.fov_

        self.get_logger().info("Plan fleet mission parameters:")
        self.get_logger().info(f"  - Boundary points: {len(request.boundary)}")
        self.get_logger().info(f"  - Total drones: {len(request.drones)}")
        self.get_logger().info(f"  - Altitude: {self.altitude_} m")
        self.get_logger().info(
            f"  - FOV: {planning_fov}° (requested: {req_fov}°, default param: {self.fov_}°)"
        )
        self.get_logger().info(f"  - Overlap: {self.overlap_ * 100:.1f}%")
        for i, drone in enumerate(request.drones):
            drone_type = getattr(drone, "drone_type", "standard")
            self.get_logger().info(
                f"    Drone [{i}] id='{drone.id}', type='{drone_type}' | "
                f"Base: ({drone.base_location.latitude:.6f}, {drone.base_location.longitude:.6f}, {drone.base_location.altitude:.1f}m) | "
                f"Current: ({drone.current_location.latitude:.6f}, {drone.current_location.longitude:.6f}, {drone.current_location.altitude:.1f}m)"
            )

        try:
            # 1. Convert input boundary to List[LatLon] (lat, lon)
            self.get_logger().info(f"[Stage 1/5] Extracting {len(request.boundary)} boundary coordinates...")
            boundary_points: List[LatLon] = [
                (point.latitude, point.longitude) for point in request.boundary
            ]
            self.get_logger().info(
                f"[Stage 1/5] Successfully extracted {len(boundary_points)} boundary vertices."
            )

            drone_count: int = len(request.drones)

            # 2. Partition boundary into regions (one per drone)
            self.get_logger().info(
                f"[Stage 2/5] Partitioning boundary polygon into {drone_count} region(s)..."
            )
            drone_partitions: List[List[LatLon]] = split_boundary(
                drone_count=drone_count,
                boundary=boundary_points,
            )
            self.get_logger().info(
                f"[Stage 2/5] Boundary partitioned into {len(drone_partitions)} region(s)."
            )
            for idx, part in enumerate(drone_partitions):
                self.get_logger().info(f"  Partition [{idx}]: {len(part)} vertices")

            if len(drone_partitions) < drone_count:
                self.get_logger().warn(
                    f"[Stage 2/5] Split returned {len(drone_partitions)} partitions for {drone_count} drones. "
                    "Some drones will reuse the last partition!"
                )

            # Convert ROS drone messages to geospatial Drone objects
            self.get_logger().info(
                f"[Stage 3/5] Initializing {len(request.drones)} geospatial drone instances..."
            )
            fleet_drones: List[GeoDrone] = [
                GeoDrone(
                    id=drone.id,
                    current_location=(
                        drone.current_location.latitude,
                        drone.current_location.longitude,
                        drone.current_location.altitude,
                    ),
                    base_location=(
                        drone.base_location.latitude,
                        drone.base_location.longitude,
                        drone.base_location.altitude,
                    ),
                )
                for drone in request.drones
            ]
            self.get_logger().info(
                f"[Stage 3/5] Geospatial drone instances initialized for: {[d.id for d in fleet_drones]}"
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
            self.get_logger().info(
                "[Stage 4/5] Generating survey patterns and optimizing entry points per drone..."
            )

            for i, drone_geo in enumerate(fleet_drones):
                raw_drone = request.drones[i]
                if i < len(drone_partitions):
                    partition: List[LatLon] = drone_partitions[i]
                    self.get_logger().info(
                        f"  Drone [{i + 1}/{len(fleet_drones)}] '{drone_geo.id}': Assigned partition {i} ({len(partition)} vertices)."
                    )
                else:
                    partition = drone_partitions[-1]
                    self.get_logger().warn(
                        f"  Drone [{i + 1}/{len(fleet_drones)}] '{drone_geo.id}': Fallback to partition {len(drone_partitions) - 1} "
                        f"({len(partition)} vertices) due to partition deficit."
                    )

                # Convert partition to Boundary ROS message
                boundary_msg = Boundary()
                for lat, lon in partition:
                    p = GeoPoint()
                    p.latitude = lat
                    p.longitude = lon
                    boundary_msg.points.append(p)

                # 3. Generate lawnmower survey waypoints
                self.get_logger().info(
                    f"  Drone '{drone_geo.id}': Computing survey grid (alt={self.altitude_}m, fov={planning_fov}°, overlap={self.overlap_ * 100:.0f}%)..."
                )
                survey_wps: List[GeoWaypoint] = generate_survey(
                    boundary=partition,
                    altitude=self.altitude_,
                    fov=planning_fov,
                    overlap=self.overlap_,
                )
                self.get_logger().info(
                    f"  Drone '{drone_geo.id}': Generated {len(survey_wps)} raw survey waypoints."
                )

                if not survey_wps:
                    self.get_logger().warn(
                        f"  Drone '{drone_geo.id}': 0 survey waypoints generated! Partition may be too narrow or parameters incompatible."
                    )

                # 4. Head vs. Tail Waypoint Entry Direction
                # If the drone's start location is closer to the tail (last waypoint),
                # reverse the waypoints list to avoid flying over the entire partition first.
                if len(survey_wps) >= 2:
                    d_head = haversine_distance(
                        drone_geo.current_location,
                        survey_wps[0],
                    )
                    d_tail = haversine_distance(
                        drone_geo.current_location,
                        survey_wps[-1],
                    )

                    if d_tail < d_head:
                        self.get_logger().info(
                            f"  Drone '{drone_geo.id}': Tail entry is closer ({d_tail:.1f}m < {d_head:.1f}m). "
                            "Reversing survey waypoints."
                        )
                        survey_wps.reverse()
                    else:
                        self.get_logger().info(
                            f"  Drone '{drone_geo.id}': Head entry is closer ({d_head:.1f}m <= {d_tail:.1f}m). "
                            "Maintaining survey waypoint order."
                        )
                elif len(survey_wps) == 1:
                    self.get_logger().info(
                        f"  Drone '{drone_geo.id}': Single waypoint generated; skipping entry direction optimization."
                    )
                else:
                    self.get_logger().warn(
                        f"  Drone '{drone_geo.id}': No waypoints available for entry direction check."
                    )

                # Convert to Waypoint ROS messages
                waypoint_msgs: List[WaypointMsg] = []
                for lat, lon, alt in survey_wps:
                    w = WaypointMsg()
                    w.latitude = lat
                    w.longitude = lon
                    w.altitude = alt
                    waypoint_msgs.append(w)

                # 5. Assemble unified DroneMissionPlan
                plan = DroneMissionPlan()
                plan.drone_id = drone_geo.id
                plan.drone_namespace = f"/{drone_geo.id.lstrip('/')}"
                plan.boundary = boundary_msg
                plan.waypoints = waypoint_msgs
                plan.home_location = raw_drone.base_location

                response.drone_plans.append(plan)
                self.get_logger().info(
                    f"  Drone '{drone_geo.id}': Mission plan assembled successfully "
                    f"(namespace='{plan.drone_namespace}', boundary={len(plan.boundary.points)} pts, waypoints={len(waypoint_msgs)} pts)."
                )

            total_waypoints = sum(len(p.waypoints) for p in response.drone_plans)
            response.success = True
            response.message = (
                f"Successfully generated mission plans for {len(response.drone_plans)} drones "
                f"({total_waypoints} total waypoints)."
            )
            self.get_logger().info(f"[Stage 5/5] {response.message}")

        except Exception as e:
            self.get_logger().error(f"Failed to plan fleet mission: {e}\n{traceback.format_exc()}")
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

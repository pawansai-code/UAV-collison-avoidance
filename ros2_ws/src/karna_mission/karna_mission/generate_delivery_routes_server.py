#!/usr/bin/env python3

from typing import List

import rclpy
from rclpy.node import Node

from karna_interfaces.msg import (
    DeliveryRoute as DeliveryRouteMsg,
    Drone as DroneMsg,
    Waypoint as WaypointMsg,
    GeoPoint,
)
from karna_interfaces.srv import GenerateDeliveryRoutes

from karna_geospatial import (
    Drone,
    Survivor,
    generate_delivery_routes,
)


class GenerateDeliveryRoutesServer(Node):
    """
    ROS2 service server for generating optimized
    survivor delivery routes.
    """

    def __init__(self) -> None:
        super().__init__(
            "generate_delivery_routes_server"
        )

        # ----------------------------------------------------
        # Parameters
        # ----------------------------------------------------

        self.declare_parameter(
            "delivery_altitude",
            6.0,
        )

        self.declare_parameter(
            "payload_per_drone",
            5,
        )

        self.delivery_altitude_: float = (
            self.get_parameter(
                "delivery_altitude"
            ).value
        )

        self.payload_per_drone_: int = (
            self.get_parameter(
                "payload_per_drone"
            ).value
        )

        # ----------------------------------------------------
        # Service
        # ----------------------------------------------------

        self.service_ = self.create_service(
            GenerateDeliveryRoutes,
            "generate_delivery_routes",
            self.generate_delivery_routes_callback,
        )

        self.get_logger().info(
            "Generate delivery routes service ready."
        )

        self.get_logger().info(
            f"Delivery altitude: "
            f"{self.delivery_altitude_:.2f} m"
        )

        self.get_logger().info(
            f"Payload per drone: "
            f"{self.payload_per_drone_}"
        )

    # ========================================================
    # SERVICE CALLBACK
    # ========================================================

    def generate_delivery_routes_callback(
        self,
        request: GenerateDeliveryRoutes.Request,
        response: GenerateDeliveryRoutes.Response,
    ) -> GenerateDeliveryRoutes.Response:
        """
        Generate delivery routes from the ROS2 request.
        """

        try:

            drones: List[Drone] = (
                self._convert_drones(
                    request.drones
                )
            )

            survivors: List[Survivor] = (
                self._convert_survivors(
                    request.survivors
                )
            )

            self.get_logger().info(
                f"Generating delivery routes for {len(drones)} drones "
                f"and {len(survivors)} survivors."
            )

            routes = generate_delivery_routes(
                drones=drones,
                survivors=survivors,
                delivery_altitude=(
                    self.delivery_altitude_
                ),
                payload_per_drone=(
                    self.payload_per_drone_
                ),
            )

            response.routes = [
                self._convert_route(route)
                for route in routes
            ]

            response.success = True
            response.message = (
                "Delivery routes generated successfully."
            )

        except Exception as error:

            self.get_logger().error(
                f"Failed to generate delivery routes: "
                f"{error}"
            )

            response.routes = []
            response.success = False
            response.message = str(error)

        return response

    # ========================================================
    # ROS → GEOSPATIAL
    # ========================================================

    def _convert_drones(
        self,
        drone_messages: List[DroneMsg],
    ) -> List[Drone]:
        """
        Convert ROS Drone messages into
        geospatial Drone objects.
        """

        drones: List[Drone] = []

        for drone_message in drone_messages:

            current_location = (
                drone_message.current_location.latitude,
                drone_message.current_location.longitude,
                drone_message.current_location.altitude,
            )

            base_location = (
                drone_message.base_location.latitude,
                drone_message.base_location.longitude,
                drone_message.base_location.altitude,
            )

            drones.append(
                Drone(
                    id=drone_message.id,
                    current_location=current_location,
                    base_location=base_location,
                )
            )

        return drones

    def _convert_survivors(
        self,
        survivor_messages: List[GeoPoint],
    ) -> List[Survivor]:
        """
        Convert ROS GeoPoint messages into
        geospatial Survivor objects.
        """

        survivors: List[Survivor] = []

        for survivor_message in survivor_messages:

            survivors.append(
                Survivor(
                    location=(
                        survivor_message.latitude,
                        survivor_message.longitude,
                    )
                )
            )

        return survivors

    # ========================================================
    # GEOSPATIAL → ROS
    # ========================================================

    def _convert_route(
        self,
        route,
    ) -> DeliveryRouteMsg:
        """
        Convert a geospatial DeliveryRoute into
        a ROS DeliveryRoute message.
        """

        message = DeliveryRouteMsg()

        message.drone_id = route.drone_id
        message.distance = route.distance

        for latitude, longitude, altitude in route.waypoints:

            waypoint = WaypointMsg()

            waypoint.latitude = latitude
            waypoint.longitude = longitude
            waypoint.altitude = altitude

            message.waypoints.append(
                waypoint
            )

        return message


def main(args=None):

    try:

        rclpy.init(args=args)

        node = GenerateDeliveryRoutesServer()

        rclpy.spin(node)

        node.destroy_node()

        rclpy.shutdown()

    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
#!/usr/bin/env python3

import rclpy

from rclpy.node import Node

from karna_interfaces.msg import (
    Drone,
    GeoPoint,
)

from karna_interfaces.srv import (
    GenerateDeliveryRoutes,
)


class GenerateDeliveryRoutesClient(Node):

    def __init__(self) -> None:
        super().__init__(
            "generate_delivery_routes_client"
        )

        self.client_ = self.create_client(
            GenerateDeliveryRoutes,
            "generate_delivery_routes",
        )

        while not self.client_.wait_for_service(
            timeout_sec=1.0
        ):
            self.get_logger().info(
                "Waiting for generate_delivery_routes service..."
            )

        self.send_request()
    

    def send_request(self) -> None:

        request = GenerateDeliveryRoutes.Request()

        # ----------------------------------------------------
        # Drones
        # ----------------------------------------------------

        drone_1 = Drone()

        drone_1.id = "drone_1"

        drone_1.current_location.latitude = (
            13.09436012438336
        )
        drone_1.current_location.longitude = (
            79.97274813684517
        )
        drone_1.current_location.altitude = 8.0

        drone_1.base_location.latitude = (
            13.0930294
        )
        drone_1.base_location.longitude = (
            79.9730735
        )
        drone_1.base_location.altitude = 0.0

        drone_2 = Drone()

        drone_2.id = "drone_2"

        drone_2.current_location.latitude = (
            13.093864890188854
        )
        drone_2.current_location.longitude = (
            79.9736291686117
        )
        drone_2.current_location.altitude = 8.0

        drone_2.base_location.latitude = (
            13.0930294
        )
        drone_2.base_location.longitude = (
            79.9731395
        )
        drone_2.base_location.altitude = 0.0

        request.drones = [
            drone_1,
            drone_2,
        ]

        # ----------------------------------------------------
        # Survivors
        # ----------------------------------------------------

        survivor_coordinates = [
            (13.0942055, 79.9728521),
            (13.0943239, 79.973533),
            (13.0941014, 79.9731936),
            (13.0938463, 79.9728856),
            (13.0940953, 79.9735183),
            (13.0932488, 79.9736501),
            (13.0933604, 79.9730543),
            (13.0935824, 79.9733201),
            (13.0938148, 79.9731138),
            (13.0934429, 79.9728618),
        ]

        for latitude, longitude in (
            survivor_coordinates
        ):

            survivor = GeoPoint()

            survivor.latitude = latitude
            survivor.longitude = longitude

            request.survivors.append(
                survivor
            )

        # ----------------------------------------------------
        # Call service
        # ----------------------------------------------------

        future = self.client_.call_async(
            request
        )

        future.add_done_callback(
            self._response_callback
        )

    def _response_callback(
        self,
        future,
    ) -> None:

        try:

            response = future.result()

        except Exception as error:

            self.get_logger().error(
                f"Service call failed: {error}"
            )

            rclpy.shutdown()
            return

        print("\n" + "=" * 60)
        print("DELIVERY ROUTES")
        print("=" * 60)

        print(
            f"Success: {response.success}"
        )

        print(
            f"Message: {response.message}"
        )

        for route in response.routes:

            print("\n" + route.drone_id)
            print(
                f"Distance: "
                f"{route.distance:.2f} m"
            )

            for index, waypoint in enumerate(
                route.waypoints,
                start=1,
            ):

                print(
                    f"  {index:02d}: "
                    f"({waypoint.latitude:.8f}, "
                    f"{waypoint.longitude:.8f}, "
                    f"{waypoint.altitude:.2f})"
                )

        print("=" * 60)

        self.destroy_node()
        rclpy.shutdown()


def main(args=None):

    rclpy.init(args=args)
    node = GenerateDeliveryRoutesClient()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        print()
    finally:
        if rclpy.ok():
            node.destroy_node()
            rclpy.shutdown()


if __name__ == "__main__":
    main()
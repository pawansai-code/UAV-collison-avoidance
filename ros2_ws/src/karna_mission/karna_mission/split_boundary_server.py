#!/usr/bin/env python3

import rclpy
from rclpy.node import Node

from karna_geospatial import split_boundary

from karna_interfaces.msg import GeoPoint, Boundary
from karna_interfaces.srv import SplitBoundary

class SplitBoundaryServerNode(Node):

    def __init__(self):
        super().__init__("split_boundary_server")

        self.service = self.create_service(
            SplitBoundary,
            "split_boundary",
            self.split_boundary_callback,
        )

        self.get_logger().info(
            "Boundary Splitter Started Successfully."
        )

    def split_boundary_callback(self, request, response):

        boundary = [
            (point.latitude, point.longitude)
            for point in request.boundary
        ]

        try:

            result = split_boundary(
                drone_count=request.drone_count,
                boundary=boundary,
            )

            for drone_boundary in result:

                boundary_msg = Boundary()

                for lat, lon in drone_boundary:

                    point = GeoPoint()
                    point.latitude = lat
                    point.longitude = lon

                    boundary_msg.points.append(point)

                response.drone_boundaries.append(
                    boundary_msg
                )

            response.success = True
            response.message = "Boundary split successfully."

        except Exception as e:

            response.success = False
            response.message = str(e)

        return response


def main(args=None):

    try:

        rclpy.init(args=args)

        node = SplitBoundaryServerNode()

        rclpy.spin(node)

        node.destroy_node()

        rclpy.shutdown()

    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
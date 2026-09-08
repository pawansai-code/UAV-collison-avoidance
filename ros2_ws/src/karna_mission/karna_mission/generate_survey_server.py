#!/usr/bin/env python3

import rclpy
from rclpy.node import Node

from karna_interfaces.msg import Waypoint    
from karna_interfaces.srv import GenerateSurvey

from karna_geospatial import generate_survey


class GenerateSurveyServerNode(Node):

    def __init__(self):
        super().__init__('generate_survey_server')

        # ---------------------------------------------------------
        # PARAMETERS
        # ---------------------------------------------------------

        self.declare_parameter('altitude', 8.0)
        self.declare_parameter('fov', 22.0)
        self.declare_parameter('overlap', 0.20)

        self.altitude_ = (
            self.get_parameter('altitude')
            .get_parameter_value()
            .double_value
        )

        self.fov_ = (
            self.get_parameter('fov')
            .get_parameter_value()
            .double_value
        )

        self.overlap_ = (
            self.get_parameter('overlap')
            .get_parameter_value()
            .double_value
        )

        # ---------------------------------------------------------
        # SERVICE
        # ---------------------------------------------------------

        self.generate_survey_service_ = self.create_service(
            GenerateSurvey,
            'generate_survey',
            self.generate_survey_callback,
        )

        self.get_logger().info(
            'Generate Survey Server started.'
        )

        self.get_logger().info(
            f'Altitude : {self.altitude_:.2f} m'
        )

        self.get_logger().info(
            f'FOV      : {self.fov_:.2f} degrees'
        )

        self.get_logger().info(
            f'Overlap  : {self.overlap_ * 100:.1f}%'
        )

    # =============================================================
    # SERVICE CALLBACK
    # =============================================================

    def generate_survey_callback(
        self,
        request,
        response,
    ):
        """
        Generate survey waypoints from a boundary.
        """

        self.get_logger().info(
            'Received generate_survey request.'
        )

        # ---------------------------------------------------------
        # Convert ROS GeoPoint[] to List[(lat, lon)]
        # ---------------------------------------------------------

        boundary = [
            (
                point.latitude,
                point.longitude,
            )
            for point in request.boundary
        ]

        self.get_logger().info(
            f'Boundary points: {len(boundary)}'
        )

        # ---------------------------------------------------------
        # Validate boundary
        # ---------------------------------------------------------

        if len(boundary) < 3:

            response.success = False
            response.message = (
                "Boundary must contain at least 3 points."
            )

            self.get_logger().error(
                response.message
            )

            return response

        # ---------------------------------------------------------
        # Generate survey
        # ---------------------------------------------------------

        try:

            waypoints = generate_survey(
                boundary=boundary,
                altitude=self.altitude_,
                fov=self.fov_,
                overlap=self.overlap_,
            )

        except Exception as error:

            response.success = False
            response.message = (
                f'Survey generation failed: {error}'
            )

            self.get_logger().error(
                response.message
            )

            return response

        # ---------------------------------------------------------
        # Convert Python waypoints to ROS Waypoint[]
        # ---------------------------------------------------------

        response.waypoints = [
            Waypoint(
                latitude=latitude,
                longitude=longitude,
                altitude=altitude,
            )
            for latitude, longitude, altitude
            in waypoints
        ]

        # ---------------------------------------------------------
        # Successful response
        # ---------------------------------------------------------

        response.success = True

        response.message = (
            f'Survey generated successfully. '
            f'{len(waypoints)} waypoints generated.'
        )

        self.get_logger().info(
            response.message
        )

        return response


def main(args=None):

    try:

        rclpy.init(args=args)

        node = GenerateSurveyServerNode()

        rclpy.spin(node)

        node.destroy_node()

        rclpy.shutdown()

    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
#!/usr/bin/env python3

import json
import math
import xml.etree.ElementTree as ET

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from shapely.geometry import Polygon, LineString
from shapely.affinity import rotate


class SurveyGenerator(Node):

    def __init__(self):
        super().__init__('survey_generator')

        # ---------------------------------------------------------
        # ROS PARAMETERS
        # ---------------------------------------------------------

        self.declare_parameter('kml_file', '')
        self.declare_parameter('altitude', 50.0)
        self.declare_parameter('spacing', 20.0)
        self.declare_parameter('angle', 0.0)

        self.kml_file = self.get_parameter(
            'kml_file'
        ).get_parameter_value().string_value

        self.altitude = self.get_parameter(
            'altitude'
        ).get_parameter_value().double_value

        self.spacing = self.get_parameter(
            'spacing'
        ).get_parameter_value().double_value

        self.angle = self.get_parameter(
            'angle'
        ).get_parameter_value().double_value

        # ---------------------------------------------------------
        # PUBLISHER
        # ---------------------------------------------------------

        self.waypoint_pub = self.create_publisher(
            String,
            '/survey/waypoints',
            10
        )

        self.get_logger().info('========================================')
        self.get_logger().info(' NIDAR Survey Generator')
        self.get_logger().info('========================================')

        # ---------------------------------------------------------
        # GENERATE SURVEY
        # ---------------------------------------------------------

        if not self.kml_file:
            self.get_logger().error(
                'No KML file provided.'
            )
            self.get_logger().error(
                'Use: -p kml_file:=/path/to/file.kml'
            )
            return

        try:
            waypoints = self.generate_survey()

            self.publish_waypoints(waypoints)

        except Exception as error:
            self.get_logger().error(
                f'Survey generation failed: {error}'
            )

    # =============================================================
    # KML PARSING
    # =============================================================

    def read_kml(self):

        self.get_logger().info(
            f'Reading KML: {self.kml_file}'
        )

        tree = ET.parse(self.kml_file)
        root = tree.getroot()

        coordinates_text = None

        # Search for Polygon -> outerBoundaryIs -> coordinates
        for element in root.iter():

            tag = element.tag.split('}')[-1]

            if tag == 'outerBoundaryIs':

                for child in element.iter():

                    child_tag = child.tag.split('}')[-1]

                    if child_tag == 'coordinates':
                        coordinates_text = child.text
                        break

                if coordinates_text:
                    break

        if not coordinates_text:
            raise RuntimeError(
                'No polygon outer boundary found in KML.'
            )

        gps_points = []

        for coordinate in coordinates_text.strip().split():

            values = coordinate.split(',')

            if len(values) < 2:
                continue

            longitude = float(values[0])
            latitude = float(values[1])

            altitude = 0.0

            if len(values) >= 3:
                altitude = float(values[2])

            gps_points.append(
                (
                    latitude,
                    longitude,
                    altitude
                )
            )

        if len(gps_points) < 3:
            raise RuntimeError(
                'Polygon needs at least 3 GPS points.'
            )

        # KML polygons usually repeat the first point at the end.
        if gps_points[0] == gps_points[-1]:
            gps_points.pop()

        self.get_logger().info(
            f'Polygon points: {len(gps_points)}'
        )

        return gps_points

    # =============================================================
    # GPS -> LOCAL METRIC COORDINATES
    # =============================================================

    def gps_to_local(self, gps_points):

        lat0 = sum(point[0] for point in gps_points) / len(gps_points)
        lon0 = sum(point[1] for point in gps_points) / len(gps_points)

        earth_radius = 6378137.0

        local_points = []

        for latitude, longitude, _ in gps_points:

            x = math.radians(
                longitude - lon0
            ) * earth_radius * math.cos(
                math.radians(lat0)
            )

            y = math.radians(
                latitude - lat0
            ) * earth_radius

            local_points.append(
                (x, y)
            )

        return local_points, lat0, lon0

    # =============================================================
    # LOCAL -> GPS
    # =============================================================

    def local_to_gps(
        self,
        x,
        y,
        lat0,
        lon0
    ):

        earth_radius = 6378137.0

        latitude = lat0 + math.degrees(
            y / earth_radius
        )

        longitude = lon0 + math.degrees(
            x / (
                earth_radius *
                math.cos(math.radians(lat0))
            )
        )

        return latitude, longitude

    # =============================================================
    # SURVEY GENERATION
    # =============================================================

    def generate_survey(self):

        gps_polygon = self.read_kml()

        local_points, lat0, lon0 = self.gps_to_local(
            gps_polygon
        )

        polygon = Polygon(local_points)

        if not polygon.is_valid:

            self.get_logger().warning(
                'Polygon is invalid. Attempting to repair it.'
            )

            polygon = polygon.buffer(0)

        if polygon.is_empty:

            raise RuntimeError(
                'Polygon became empty after validation.'
            )

        self.get_logger().info(
            f'Polygon area: {polygon.area:.2f} m²'
        )

        self.get_logger().info(
            f'Survey spacing: {self.spacing:.2f} m'
        )

        self.get_logger().info(
            f'Survey angle: {self.angle:.2f} degrees'
        )

        # ---------------------------------------------------------
        # ROTATE POLYGON
        #
        # We rotate the polygon so the sweep lines can always
        # be generated horizontally.
        # ---------------------------------------------------------

        rotated_polygon = rotate(
            polygon,
            -self.angle,
            origin='centroid'
        )

        min_x, min_y, max_x, max_y = (
            rotated_polygon.bounds
        )

        # Start half a spacing from the edge.
        y = min_y + self.spacing / 2.0

        transects = []

        while y <= max_y:

            sweep_line = LineString(
                [
                    (min_x - self.spacing, y),
                    (max_x + self.spacing, y)
                ]
            )

            intersection = rotated_polygon.intersection(
                sweep_line
            )

            segments = self.extract_segments(
                intersection
            )

            for segment in segments:

                coords = list(segment.coords)

                if len(coords) < 2:
                    continue

                start = coords[0]
                end = coords[-1]

                # Rotate segment back to original orientation.
                start_rotated = self.rotate_point(
                    start,
                    rotated_polygon.centroid,
                    self.angle
                )

                end_rotated = self.rotate_point(
                    end,
                    rotated_polygon.centroid,
                    self.angle
                )

                transects.append(
                    (
                        start_rotated,
                        end_rotated
                    )
                )

            y += self.spacing

        self.get_logger().info(
            f'Generated {len(transects)} survey transects.'
        )

        # ---------------------------------------------------------
        # LAWN MOWER ORDER
        # ---------------------------------------------------------

        transects.sort(
            key=lambda segment: (
                segment[0][1] + segment[1][1]
            ) / 2.0
        )

        waypoints = []

        for index, (start, end) in enumerate(transects):

            # Reverse every second transect.
            if index % 2 == 0:
                ordered = [start, end]
            else:
                ordered = [end, start]

            for x, y in ordered:

                latitude, longitude = self.local_to_gps(
                    x,
                    y,
                    lat0,
                    lon0
                )

                waypoints.append(
                    {
                        'id': len(waypoints) + 1,
                        'latitude': latitude,
                        'longitude': longitude,
                        'altitude': self.altitude
                    }
                )

        return waypoints

    # =============================================================
    # EXTRACT LINE SEGMENTS
    # =============================================================

    def extract_segments(self, geometry):

        segments = []

        if geometry.is_empty:
            return segments

        if geometry.geom_type == 'LineString':

            segments.append(geometry)

        elif geometry.geom_type == 'MultiLineString':

            for line in geometry.geoms:
                segments.append(line)

        elif geometry.geom_type == 'GeometryCollection':

            for geometry_part in geometry.geoms:

                segments.extend(
                    self.extract_segments(
                        geometry_part
                    )
                )

        return segments

    # =============================================================
    # ROTATE POINT
    # =============================================================

    def rotate_point(
        self,
        point,
        origin,
        angle_degrees
    ):

        angle = math.radians(angle_degrees)

        ox = origin.x
        oy = origin.y

        px, py = point

        dx = px - ox
        dy = py - oy

        x = (
            ox +
            dx * math.cos(angle) -
            dy * math.sin(angle)
        )

        y = (
            oy +
            dx * math.sin(angle) +
            dy * math.cos(angle)
        )

        return x, y

    # =============================================================
    # PUBLISH
    # =============================================================

    def publish_waypoints(self, waypoints):

        self.get_logger().info('----------------------------------------')
        self.get_logger().info(
            f'Total waypoints: {len(waypoints)}'
        )
        self.get_logger().info('----------------------------------------')

        for waypoint in waypoints:

            self.get_logger().info(
                f"WP {waypoint['id']:03d} | "
                f"Lat: {waypoint['latitude']:.7f} | "
                f"Lon: {waypoint['longitude']:.7f} | "
                f"Alt: {waypoint['altitude']:.2f} m"
            )

        message = String()

        message.data = json.dumps(
            {
                'type': 'survey_waypoints',
                'altitude': self.altitude,
                'spacing': self.spacing,
                'angle': self.angle,
                'waypoints': waypoints
            }
        )

        self.waypoint_pub.publish(message)

        self.get_logger().info(
            'Waypoints published on /survey/waypoints'
        )


def main(args=None):

    rclpy.init(args=args)

    node = SurveyGenerator()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
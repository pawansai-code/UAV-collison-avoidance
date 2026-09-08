#!/usr/bin/env python3

import math
from typing import List, Optional

from shapely.affinity import rotate
from shapely.geometry import (
    Polygon,
    LineString,
)

from .coordinates import (
    latlon_to_polygon,
)
from .geometry import validate_polygon
from .types import (
    LatLon,
    Waypoint,
    XY,
    Transect,
)


# ============================================================
# PUBLIC API
# ============================================================


def generate_survey(
    boundary: List[LatLon],
    altitude: float,
    fov: float,
    overlap: float,
    angle: Optional[float] = None,
) -> List[Waypoint]:
    """
    Generate a lawn-mower survey path.

    Args:
        boundary:
            Survey boundary as:
            [(latitude, longitude), ...]

        altitude:
            Drone altitude above the surveyed ground in meters.

        fov:
            Camera horizontal field of view in degrees.

        overlap:
            Desired overlap between adjacent camera swaths.

            Example:
                0.20 = 20%
                0.30 = 30%

        angle:
            Survey direction in degrees.

            If None, the algorithm automatically searches
            for an efficient survey angle.

    Returns:
        List of waypoints:

            [
                (latitude, longitude, altitude),
                ...
            ]
    """

    _validate_survey_inputs(
        boundary,
        altitude,
        fov,
        overlap,
    )

    polygon, transformer = latlon_to_polygon(
        boundary
    )

    polygon = validate_polygon(
        polygon
    )

    swath_width = _calculate_swath_width(
        altitude,
        fov,
    )

    spacing = _calculate_spacing(
        swath_width,
        overlap,
    )

    if angle is None:

        survey_angle = _find_optimal_angle(
            polygon,
            spacing,
        )

    else:

        survey_angle = angle % 180.0

    transects = _generate_transects(
        polygon,
        spacing,
        survey_angle,
    )

    ordered_transects = _order_transects(
        transects
    )

    return _transects_to_waypoints(
        ordered_transects,
        transformer,
        altitude,
    )


# ============================================================
# INPUT VALIDATION
# ============================================================


def _validate_survey_inputs(
    boundary: List[LatLon],
    altitude: float,
    fov: float,
    overlap: float,
) -> None:
    """
    Validate survey-generation inputs.
    """

    if len(boundary) < 3:
        raise ValueError(
            "Boundary must contain at least 3 points."
        )

    if altitude <= 0:
        raise ValueError(
            "Altitude must be greater than 0."
        )

    if fov <= 0 or fov >= 180:
        raise ValueError(
            "FOV must be between 0 and 180 degrees."
        )

    if overlap < 0 or overlap >= 1:
        raise ValueError(
            "Overlap must satisfy 0 <= overlap < 1."
        )


# ============================================================
# CAMERA / SPACING
# ============================================================


def _calculate_swath_width(
    altitude: float,
    fov: float,
) -> float:
    """
    Calculate the camera ground swath width.

    Formula:

        width = 2 * altitude * tan(FOV / 2)

    FOV is assumed to be the horizontal FOV
    perpendicular to the flight direction.
    """

    fov_radians = math.radians(
        fov
    )

    return (
        2.0
        * altitude
        * math.tan(fov_radians / 2.0)
    )


def _calculate_spacing(
    swath_width: float,
    overlap: float,
) -> float:
    """
    Calculate distance between adjacent transects.

    Example:

        swath = 3.0 m
        overlap = 0.20

        spacing = 3.0 * (1 - 0.20)
                = 2.4 m
    """

    return swath_width * (
        1.0 - overlap
    )


# ============================================================
# OPTIMAL ANGLE
# ============================================================


def _find_optimal_angle(
    polygon: Polygon,
    spacing: float,
) -> float:
    """
    Find an efficient survey orientation.

    The search is performed in two stages:

    1. Coarse search:
       every 5 degrees.

    2. Fine search:
       every 1 degree around the best coarse angle.

    The score is based on the complete path distance,
    including movement between transects.
    """

    best_angle = 0.0
    best_distance = float("inf")

    # --------------------------------------------------------
    # Coarse search
    # --------------------------------------------------------

    for angle in range(0, 180, 5):

        transects = _generate_transects(
            polygon,
            spacing,
            float(angle),
        )

        ordered = _order_transects(
            transects
        )

        distance = _calculate_path_distance(
            ordered
        )

        if distance < best_distance:

            best_distance = distance
            best_angle = float(angle)

    # --------------------------------------------------------
    # Fine search around best angle
    # --------------------------------------------------------

    start = max(
        0.0,
        best_angle - 5.0,
    )

    end = min(
        180.0,
        best_angle + 5.0,
    )

    angle = start

    while angle <= end:

        transects = _generate_transects(
            polygon,
            spacing,
            angle,
        )

        ordered = _order_transects(
            transects
        )

        distance = _calculate_path_distance(
            ordered
        )

        if distance < best_distance:

            best_distance = distance
            best_angle = angle

        angle += 1.0

    return best_angle


# ============================================================
# TRANSECT GENERATION
# ============================================================


def _generate_transects(
    polygon: Polygon,
    spacing: float,
    angle: float,
) -> List[Transect]:
    """
    Generate survey transects across a polygon.

    The survey region is first inset by half the transect
    spacing. This guarantees that the drone flight path
    maintains the required edge clearance from the actual
    boundary, regardless of the boundary's orientation.

    The transect-to-transect spacing remains unchanged.

    Edge clearance:
        edge_offset = spacing / 2

    Important:
        The original polygon is NOT modified.
        The inset polygon is used only to determine where
        the drone is allowed to fly.
    """

    if spacing <= 0:
        raise ValueError(
            "Spacing must be greater than 0."
        )

    # --------------------------------------------------------
    # Edge clearance
    # --------------------------------------------------------
    #
    # Keep the requested half-spacing clearance from the
    # boundary.
    #
    edge_offset = spacing / 2.0

    # --------------------------------------------------------
    # Create an inward-offset polygon
    # --------------------------------------------------------
    #
    # This is the important change.
    #
    # Instead of manually moving X/Y coordinates, we shrink
    # the polygon by the required edge distance.
    #
    # This guarantees the flight path stays at least
    # edge_offset meters away from the ORIGINAL boundary.
    #
    survey_region = polygon.buffer(
        -edge_offset
    )

    if survey_region.is_empty:
        return []

    # --------------------------------------------------------
    # Rotate survey region
    # --------------------------------------------------------
    #
    # Use the ORIGINAL polygon centroid as the rotation
    # origin. This is important because the same origin must
    # be used when rotating the transect points back.
    #
    rotation_origin = polygon.centroid

    rotated_region = rotate(
        survey_region,
        -angle,
        origin=rotation_origin,
    )

    if rotated_region.is_empty:
        return []

    min_x, min_y, max_x, max_y = (
        rotated_region.bounds
    )

    transects = []

    # --------------------------------------------------------
    # Generate horizontal sweep lines
    # --------------------------------------------------------
    #
    # We no longer manually apply spacing/2 to Y.
    #
    # The inset polygon has already created the required
    # clearance from ALL boundaries.
    #
    y = min_y

    while y <= max_y:

        # Extend the sweep line beyond the region so that
        # Shapely can find the complete intersection.
        sweep_line = LineString([
            (
                min_x - spacing,
                y,
            ),
            (
                max_x + spacing,
                y,
            ),
        ])

        intersection = (
            rotated_region.intersection(
                sweep_line
            )
        )

        segments = _extract_segments(
            intersection
        )

        for segment in segments:

            coords = list(
                segment.coords
            )

            if len(coords) < 2:
                continue

            start = coords[0]
            end = coords[-1]

            # ------------------------------------------------
            # No manual X trimming!
            # ------------------------------------------------
            #
            # The endpoints are already correctly positioned
            # because they came from the inset polygon.
            #
            # This fixes the problem with diagonal boundaries.
            #
            # ------------------------------------------------

            # Rotate endpoints back to the original
            # coordinate system.
            start = _rotate_point(
                start,
                rotation_origin,
                angle,
            )

            end = _rotate_point(
                end,
                rotation_origin,
                angle,
            )

            transects.append(
                (
                    start,
                    end,
                )
            )

        y += spacing

    return transects


# ============================================================
# GEOMETRY SEGMENT EXTRACTION
# ============================================================


def _extract_segments(
    geometry,
) -> List[LineString]:
    """
    Extract LineString objects from a Shapely geometry.

    Handles:

        LineString
        MultiLineString
        GeometryCollection
    """

    segments = []

    if geometry.is_empty:
        return segments

    if geometry.geom_type == "LineString":

        segments.append(
            geometry
        )

    elif geometry.geom_type == "MultiLineString":

        for line in geometry.geoms:

            segments.append(
                line
            )

    elif geometry.geom_type == "GeometryCollection":

        for part in geometry.geoms:

            segments.extend(
                _extract_segments(
                    part
                )
            )

    return segments


# ============================================================
# POINT ROTATION
# ============================================================


def _rotate_point(
    point: XY,
    origin,
    angle_degrees: float,
) -> XY:
    """
    Rotate a point around an origin.
    """

    angle = math.radians(
        angle_degrees
    )

    ox = origin.x
    oy = origin.y

    px, py = point

    dx = px - ox
    dy = py - oy

    x = (
        ox
        + dx * math.cos(angle)
        - dy * math.sin(angle)
    )

    y = (
        oy
        + dx * math.sin(angle)
        + dy * math.cos(angle)
    )

    return x, y


# ============================================================
# TRANSECT ORDERING
# ============================================================


def _order_transects(
    transects: List[Transect],
) -> List[Transect]:
    """
    Order transects in a lawn-mower pattern.

    Example:

        → → → → →
        ← ← ← ← ←
        → → → → →
        ← ← ← ← ←
    """

    if not transects:
        return []

    # Sort from south/bottom to north/top.
    sorted_transects = sorted(
        transects,
        key=lambda segment: (
            segment[0][1]
            + segment[1][1]
        ) / 2.0,
    )

    ordered = []

    for index, segment in enumerate(
        sorted_transects
    ):

        start, end = segment

        if index % 2 == 0:

            ordered.append(
                (start, end)
            )

        else:

            ordered.append(
                (end, start)
            )

    return ordered


# ============================================================
# PATH DISTANCE
# ============================================================


def _calculate_path_distance(
    transects: List[Transect],
) -> float:
    """
    Calculate total flight distance.

    Includes:

        - distance along each transect
        - distance between consecutive transects
    """

    if not transects:
        return float("inf")

    total_distance = 0.0

    previous_end = None

    for start, end in transects:

        # Distance from previous transect.
        if previous_end is not None:

            total_distance += _distance(
                previous_end,
                start,
            )

        # Distance along transect.
        total_distance += _distance(
            start,
            end,
        )

        previous_end = end

    return total_distance


def _distance(
    first: XY,
    second: XY,
) -> float:
    """
    Euclidean distance between two local XY points.
    """

    dx = second[0] - first[0]
    dy = second[1] - first[1]

    return math.hypot(
        dx,
        dy,
    )


# ============================================================
# LOCAL XY → GPS WAYPOINTS
# ============================================================


def _transects_to_waypoints(
    transects: List[Transect],
    transformer,
    altitude: float,
) -> List[Waypoint]:
    """
    Convert ordered local XY transects into
    GPS waypoints.
    """

    waypoints = []

    for start, end in transects:

        for x, y in (
            start,
            end,
        ):

            lon, lat = transformer.transform(
                x,
                y,
            )

            waypoints.append(
                (
                    lat,
                    lon,
                    altitude,
                )
            )

    return waypoints
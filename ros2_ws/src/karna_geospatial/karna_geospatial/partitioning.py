#!/usr/bin/env python3

from typing import List, Tuple

from shapely import make_valid
from shapely.geometry import Polygon, LineString
from shapely.ops import split

from .coordinates import (
    latlon_to_polygon,
    polygon_to_latlon,
)
from .geometry import validate_polygon


LatLon = Tuple[float, float]


def split_boundary(
    drone_count: int,
    boundary: List[LatLon],
) -> List[List[LatLon]]:
    """
    Split a Lat/Lon boundary into regions for multiple drones.

    Args:
        drone_count:
            Number of drone regions required.

        boundary:
            Boundary as [(latitude, longitude), ...].

    Returns:
        List of boundaries, one for each drone.

        Example for 3 drones:

        [
            [(lat, lon), ...],
            [(lat, lon), ...],
            [(lat, lon), ...],
        ]
    """

    if drone_count < 1:
        raise ValueError(
            "drone_count must be at least 1."
        )

    polygon, transformer = latlon_to_polygon(boundary)

    drone_polygons = split_polygon(
        polygon,
        drone_count,
    )

    return [
        polygon_to_latlon(
            drone_polygon,
            transformer,
        )
        for drone_polygon in drone_polygons
    ]


def split_polygon(
    polygon: Polygon,
    drone_count: int,
) -> List[Polygon]:
    """
    Split a polygon into approximately equal-area regions.

    The splitting is performed recursively.
    """

    polygon = validate_polygon(polygon)

    if drone_count < 1:
        raise ValueError(
            "drone_count must be at least 1."
        )

    if drone_count == 1:
        return [polygon]

    regions = [polygon]

    while len(regions) < drone_count:

        # Split the largest current region.
        region = max(
            regions,
            key=lambda p: p.area,
        )

        regions.remove(region)

        parts = _split_polygon_once(region)

        regions.extend(parts)

    return regions


def _split_polygon_once(
    polygon: Polygon,
) -> List[Polygon]:
    """
    Split a polygon into two approximately equal-area regions.
    """

    min_x, min_y, max_x, max_y = polygon.bounds

    width = max_x - min_x
    height = max_y - min_y

    if width >= height:
        return _split_vertically(
            polygon,
            min_x,
            min_y,
            max_x,
            max_y,
        )

    return _split_horizontally(
        polygon,
        min_x,
        min_y,
        max_x,
        max_y,
    )


def _split_vertically(
    polygon: Polygon,
    min_x: float,
    min_y: float,
    max_x: float,
    max_y: float,
) -> List[Polygon]:

    low = min_x
    high = max_x

    target_area = polygon.area / 2

    for _ in range(60):

        middle = (low + high) / 2

        cutter = Polygon([
            (min_x - 1, min_y - 1),
            (middle, min_y - 1),
            (middle, max_y + 1),
            (min_x - 1, max_y + 1),
        ])

        first_part = polygon.intersection(cutter)

        if first_part.area < target_area:
            low = middle
        else:
            high = middle

    cut_x = (low + high) / 2

    line = LineString([
        (cut_x, min_y - 1),
        (cut_x, max_y + 1),
    ])

    return _perform_split(polygon, line)


def _split_horizontally(
    polygon: Polygon,
    min_x: float,
    min_y: float,
    max_x: float,
    max_y: float,
) -> List[Polygon]:

    low = min_y
    high = max_y

    target_area = polygon.area / 2

    for _ in range(60):

        middle = (low + high) / 2

        cutter = Polygon([
            (min_x - 1, min_y - 1),
            (max_x + 1, min_y - 1),
            (max_x + 1, middle),
            (min_x - 1, middle),
        ])

        first_part = polygon.intersection(cutter)

        if first_part.area < target_area:
            low = middle
        else:
            high = middle

    cut_y = (low + high) / 2

    line = LineString([
        (min_x - 1, cut_y),
        (max_x + 1, cut_y),
    ])

    return _perform_split(polygon, line)


def _perform_split(
    polygon: Polygon,
    line: LineString,
) -> List[Polygon]:

    result = split(polygon, line)

    parts = []

    for geometry in result.geoms:

        geometry = make_valid(geometry)

        if geometry.is_empty:
            continue

        if geometry.geom_type != "Polygon":
            continue

        if geometry.area <= 0:
            continue

        parts.append(geometry)

    if len(parts) != 2:
        raise RuntimeError(
            "Polygon could not be split into exactly two regions."
        )

    return parts
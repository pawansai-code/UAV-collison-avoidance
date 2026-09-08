#!/usr/bin/env python3

from typing import List

from pyproj import CRS, Transformer
from shapely.geometry import Polygon

from .types import LatLon


def _create_transformers(
    boundary: List[LatLon],
) -> tuple[Transformer, Transformer]:
    """
    Create transformations between WGS84 latitude/longitude
    and a local metric coordinate system.

    The local coordinate system is centered on the boundary.

    Returns:
        to_xy:
            WGS84 -> local XY coordinates in meters.

        to_latlon:
            local XY coordinates -> WGS84.
    """

    if not boundary:
        raise ValueError("Boundary cannot be empty.")

    center_lat = sum(
        lat for lat, _ in boundary
    ) / len(boundary)

    center_lon = sum(
        lon for _, lon in boundary
    ) / len(boundary)

    wgs84 = CRS.from_epsg(4326)

    local_crs = CRS.from_proj4(
        f"+proj=aeqd "
        f"+lat_0={center_lat} "
        f"+lon_0={center_lon} "
        f"+datum=WGS84 "
        f"+units=m "
        f"+no_defs"
    )

    to_xy = Transformer.from_crs(
        wgs84,
        local_crs,
        always_xy=True,
    )

    to_latlon = Transformer.from_crs(
        local_crs,
        wgs84,
        always_xy=True,
    )

    return to_xy, to_latlon


def latlon_to_polygon(
    boundary: List[LatLon],
) -> tuple[Polygon, Transformer]:
    """
    Convert a Lat/Lon boundary into a local metric
    Shapely Polygon.

    Input:
        [
            (latitude, longitude),
            ...
        ]

    Returns:
        polygon:
            Shapely Polygon in meters.

        transformer:
            Transformer for converting local XY
            coordinates back to Lat/Lon.
    """

    if len(boundary) < 3:
        raise ValueError(
            "Boundary must contain at least 3 points."
        )

    to_xy, to_latlon = _create_transformers(
        boundary
    )

    xy_points = []

    for lat, lon in boundary:

        x, y = to_xy.transform(
            lon,
            lat,
        )

        xy_points.append(
            (x, y)
        )

    # Shapely can handle an unclosed ring, but explicitly
    # closing it makes the intent clear.
    if xy_points[0] != xy_points[-1]:
        xy_points.append(
            xy_points[0]
        )

    polygon = Polygon(xy_points)

    if polygon.is_empty:
        raise ValueError(
            "Boundary produced an empty polygon."
        )

    return polygon, to_latlon


def polygon_to_latlon(
    polygon: Polygon,
    transformer: Transformer,
) -> List[LatLon]:
    """
    Convert a local XY polygon back to Lat/Lon.
    """

    if polygon.is_empty:
        raise ValueError(
            "Polygon is empty."
        )

    coordinates = []

    for x, y in polygon.exterior.coords:

        lon, lat = transformer.transform(
            x,
            y,
        )

        coordinates.append(
            (lat, lon)
        )

    return coordinates
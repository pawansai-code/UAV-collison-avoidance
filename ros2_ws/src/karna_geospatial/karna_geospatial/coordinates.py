import math
from typing import List, Optional, Sequence, Tuple, Union

from pyproj import CRS, Transformer
from shapely.geometry import Polygon

from .types import LatLon, Waypoint, XY


def create_local_transformers(
    points: List[LatLon],
) -> tuple[Transformer, Transformer]:
    """
    Create transformations between WGS84 latitude/longitude
    and a local metric coordinate system.

    The coordinate system is centered on the supplied points.
    """

    if not points:
        raise ValueError(
            "Points cannot be empty."
        )

    center_lat = sum(
        lat for lat, _ in points
    ) / len(points)

    center_lon = sum(
        lon for _, lon in points
    ) / len(points)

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


def latlon_to_xy(
    points: List[LatLon],
    transformer: Transformer,
) -> List[XY]:
    """
    Convert latitude/longitude points to local XY coordinates.
    """

    result = []

    for lat, lon in points:

        x, y = transformer.transform(
            lon,
            lat,
        )

        result.append(
            (x, y)
        )

    return result


def xy_to_latlon(
    points: List[XY],
    transformer: Transformer,
) -> List[LatLon]:
    """
    Convert local XY coordinates back to latitude/longitude.
    """

    result = []

    for x, y in points:

        lon, lat = transformer.transform(
            x,
            y,
        )

        result.append(
            (lat, lon)
        )

    return result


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

    to_xy, to_latlon = create_local_transformers(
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


def haversine_distance(
    first: Union[LatLon, Waypoint, Sequence[float], float],
    second: Union[LatLon, Waypoint, Sequence[float], float],
    lat2: Optional[float] = None,
    lon2: Optional[float] = None,
) -> float:
    """
    Calculate the great-circle distance between two coordinates in meters.

    Accepts either two coordinate tuples (LatLon or Waypoint) or
    four floats (lat1, lon1, lat2, lon2).

    Args:
        first: (lat, lon) or (lat, lon, alt) tuple, or lat1 as float.
        second: (lat, lon) or (lat, lon, alt) tuple, or lon1 as float.
        lat2: Latitude of second point when using 4 float arguments.
        lon2: Longitude of second point when using 4 float arguments.

    Returns:
        Great-circle distance in meters.
    """
    if lat2 is not None and lon2 is not None:
        lat1 = float(first)
        lon1 = float(second)
    else:
        lat1 = float(first[0])
        lon1 = float(first[1])
        lat2 = float(second[0])
        lon2 = float(second[1])

    r = 6371000.0  # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return r * c

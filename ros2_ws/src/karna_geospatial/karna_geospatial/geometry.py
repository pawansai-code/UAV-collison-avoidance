#!/usr/bin/env python3

from shapely import make_valid
from shapely.geometry import Polygon


def validate_polygon(
    polygon: Polygon,
) -> Polygon:
    """
    Validate and, where possible, repair a polygon.

    Returns:
        A valid Shapely Polygon.
    """

    if polygon.is_empty:
        raise ValueError(
            "Polygon is empty."
        )

    if not polygon.is_valid:

        polygon = make_valid(
            polygon
        )

    if polygon.is_empty:
        raise ValueError(
            "Polygon could not be repaired."
        )

    if polygon.geom_type != "Polygon":
        raise ValueError(
            f"Expected Polygon, got "
            f"{polygon.geom_type}."
        )

    return polygon


def polygon_area(
    polygon: Polygon,
) -> float:
    """
    Return polygon area in square meters.
    """

    polygon = validate_polygon(
        polygon
    )

    return polygon.area
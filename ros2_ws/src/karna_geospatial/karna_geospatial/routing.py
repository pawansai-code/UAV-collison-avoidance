#!/usr/bin/env python3

import itertools
import math
from typing import List, Tuple

from .types import XY


def distance(
    first: XY,
    second: XY,
) -> float:
    """
    Calculate Euclidean distance between two XY points.
    """

    dx = second[0] - first[0]
    dy = second[1] - first[1]

    return math.hypot(
        dx,
        dy,
    )


def calculate_route_distance(
    start: XY,
    route: List[XY],
    end: XY,
) -> float:
    """
    Calculate the total distance of a route.

    Path:

        start → route[0] → ... → route[n] → end
    """

    if not route:
        return distance(
            start,
            end,
        )

    total = 0.0

    current = start

    for point in route:

        total += distance(
            current,
            point,
        )

        current = point

    total += distance(
        current,
        end,
    )

    return total


def optimize_route(
    start: XY,
    stops: List[XY],
    end: XY,
) -> Tuple[List[XY], float]:
    """
    Find the shortest route visiting every stop exactly once.

    Since each drone carries at most five kits, exhaustive
    permutation search is computationally practical.

    Returns:
        (best_route, best_distance)
    """

    if not stops:

        return [], distance(
            start,
            end,
        )

    best_route = None
    best_distance = float("inf")

    for permutation in itertools.permutations(stops):

        route_distance = calculate_route_distance(
            start,
            list(permutation),
            end,
        )

        if route_distance < best_distance:

            best_distance = route_distance
            best_route = list(permutation)

    return best_route, best_distance
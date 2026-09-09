#!/usr/bin/env python3

import itertools
from typing import List

from .coordinates import (
    create_local_transformers,
    latlon_to_xy,
    xy_to_latlon,
)
from .routing import optimize_route
from .types import (
    DeliveryRoute,
    Drone,
    Survivor,
)


DEFAULT_PAYLOAD = 5


def generate_delivery_routes(
    drones: List[Drone],
    survivors: List[Survivor],
    delivery_altitude: float,
    payload_per_drone: int = DEFAULT_PAYLOAD,
) -> List[DeliveryRoute]:
    """
    Generate optimized survivor-delivery routes.

    Each drone follows:

        current location
            ↓
        survivors
            ↓
        base location

    Current and base locations contain their own altitude.

    Survivor delivery waypoints use delivery_altitude.

    The final base waypoint uses the drone's
    base_location altitude.
    """

    _validate_inputs(
        drones,
        survivors,
        delivery_altitude,
        payload_per_drone,
    )

    if not survivors:

        return [
            DeliveryRoute(
                drone_id=drone.id,
                waypoints=[
                    drone.base_location
                ],
                distance=0.0,
            )
            for drone in drones
        ]

    # --------------------------------------------------------
    # Build 2D points for routing
    # --------------------------------------------------------

    all_points = []

    for drone in drones:

        # Ignore altitude for distance calculation.
        all_points.append(
            (
                drone.current_location[0],
                drone.current_location[1],
            )
        )

        all_points.append(
            (
                drone.base_location[0],
                drone.base_location[1],
            )
        )

    for survivor in survivors:

        all_points.append(
            survivor.location
        )

    # --------------------------------------------------------
    # Convert GPS → local XY
    # --------------------------------------------------------

    to_xy, to_latlon = create_local_transformers(
        all_points
    )

    drone_xy = {}

    for drone in drones:

        current_xy = latlon_to_xy(
            [
                (
                    drone.current_location[0],
                    drone.current_location[1],
                )
            ],
            to_xy,
        )[0]

        base_xy = latlon_to_xy(
            [
                (
                    drone.base_location[0],
                    drone.base_location[1],
                )
            ],
            to_xy,
        )[0]

        drone_xy[drone.id] = (
            current_xy,
            base_xy,
        )

    survivor_xy = latlon_to_xy(
        [
            survivor.location
            for survivor in survivors
        ],
        to_xy,
    )

    # --------------------------------------------------------
    # Find globally best assignment
    # --------------------------------------------------------

    assignment, optimized_routes = (
        _find_best_assignment(
            drones,
            survivors,
            survivor_xy,
            drone_xy,
            payload_per_drone,
        )
    )

    # --------------------------------------------------------
    # Convert result back to GPS + altitude
    # --------------------------------------------------------

    result = []

    for drone in drones:

        route_xy, route_distance = (
            optimized_routes[drone.id]
        )

        # Convert survivor XY points back to GPS.
        route_latlon = xy_to_latlon(
            route_xy,
            to_latlon,
        )

        # ----------------------------------------------------
        # Every survivor gets delivery altitude.
        # ----------------------------------------------------

        route_waypoints = [
            (
                lat,
                lon,
                delivery_altitude,
            )
            for lat, lon in route_latlon
        ]

        # ----------------------------------------------------
        # Final waypoint is drone's base station.
        #
        # Preserve the base altitude supplied by the drone.
        # ----------------------------------------------------

        route_waypoints.append(
            drone.base_location
        )

        result.append(
            DeliveryRoute(
                drone_id=drone.id,
                waypoints=route_waypoints,
                distance=route_distance,
            )
        )

    return result


def _find_best_assignment(
    drones,
    survivors,
    survivor_xy,
    drone_xy,
    capacity,
):
    """
    Search all valid survivor assignments.

    Currently optimized for two drones.

    The primary objective is:

        minimize(maximum drone route distance)

    The secondary objective is:

        minimize(total route distance)
    """

    if len(drones) != 2:

        raise ValueError(
            "The current delivery optimizer "
            "supports exactly 2 drones."
        )

    drone_a = drones[0]
    drone_b = drones[1]

    best_score = None
    best_assignment = None
    best_routes = None

    survivor_indices = range(
        len(survivors)
    )

    # --------------------------------------------------------
    # Assign a subset to drone A.
    #
    # Drone B automatically receives the remainder.
    # --------------------------------------------------------

    for count_a in range(
        max(0, len(survivors) - capacity),
        min(capacity, len(survivors)) + 1,
    ):

        for indices_a in itertools.combinations(
            survivor_indices,
            count_a,
        ):

            indices_a = set(
                indices_a
            )

            indices_b = [
                index
                for index in survivor_indices
                if index not in indices_a
            ]

            stops_a = [
                survivor_xy[index]
                for index in indices_a
            ]

            stops_b = [
                survivor_xy[index]
                for index in indices_b
            ]

            # ------------------------------------------------
            # Optimize each drone's route exactly.
            # ------------------------------------------------

            route_a, distance_a = optimize_route(
                drone_xy[drone_a.id][0],
                stops_a,
                drone_xy[drone_a.id][1],
            )

            route_b, distance_b = optimize_route(
                drone_xy[drone_b.id][0],
                stops_b,
                drone_xy[drone_b.id][1],
            )

            maximum_distance = max(
                distance_a,
                distance_b,
            )

            total_distance = (
                distance_a
                + distance_b
            )

            # Lexicographic objective:
            #
            # 1. Finish the overall mission sooner.
            # 2. If tied, fly less total distance.

            score = (
                maximum_distance,
                total_distance,
            )

            if (
                best_score is None
                or score < best_score
            ):

                best_score = score

                best_assignment = (
                    indices_a,
                    indices_b,
                )

                best_routes = {
                    drone_a.id: (
                        route_a,
                        distance_a,
                    ),
                    drone_b.id: (
                        route_b,
                        distance_b,
                    ),
                }

    return (
        best_assignment,
        best_routes,
    )


def _validate_inputs(
    drones: List[Drone],
    survivors: List[Survivor],
    delivery_altitude: float,
    payload_per_drone: int,
) -> None:
    """
    Validate delivery-generation inputs.
    """

    if len(drones) != 2:

        raise ValueError(
            "Exactly 2 drones are required."
        )

    if delivery_altitude <= 0:

        raise ValueError(
            "delivery_altitude must be greater than 0."
        )

    if payload_per_drone <= 0:

        raise ValueError(
            "payload_per_drone must be greater than 0."
        )

    max_capacity = (
        len(drones)
        * payload_per_drone
    )

    if len(survivors) > max_capacity:

        raise ValueError(
            "Not enough total payload capacity "
            "for all survivors."
        )
#!/usr/bin/env python3

from karna_geospatial import (
    Drone,
    Survivor,
    generate_delivery_routes,
)


drones = [
    Drone(
        id="drone_1",
        current_location=(13.09436012438336, 79.97274813684517, 8.0),
        base_location=(13.0930294, 79.9730735, 0.0),
    ),
    Drone(
        id="drone_2",
        current_location=(13.093864890188854, 79.9736291686117, 8.0),
        base_location=(13.0930294, 79.9731395, 0.0),
    ),
]


survivors = [
    Survivor((13.0942055, 79.9728521)),
    Survivor((13.0943239, 79.973533)),
    Survivor((13.0941014, 79.9731936)),
    Survivor((13.0938463, 79.9728856)),
    Survivor((13.0940953, 79.9735183)),
    Survivor((13.0932488, 79.9736501)),
    Survivor((13.0933604, 79.9730543)),
    Survivor((13.0935824, 79.9733201)),
    Survivor((13.0938148, 79.9731138)),
    Survivor((13.0934429, 79.9728618)),
]


routes = generate_delivery_routes(
    drones=drones,
    survivors=survivors,
    delivery_altitude=4.0,
    payload_per_drone=5,
)


for route in routes:

    print(f"\n{route.drone_id}")
    print(f"Distance: {route.distance:.2f} m")

    for index, (lat, lon, alt) in enumerate(
        route.waypoints,
        start=1,
    ):
        print(
            f"  {index:02d}: "
            f"({lat:.8f}, {lon:.8f}, {alt:.8f})"
        )
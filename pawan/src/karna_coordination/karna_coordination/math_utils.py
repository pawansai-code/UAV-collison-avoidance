"""
RudraYantramanav NIDAR Drone Software System
Package: karna_coordination
Module: math_utils

Core spatial mathematics and trajectory prediction library for Priority-Based
Sequential Collision Avoidance (PSCA). Pure, deterministic, ROS-independent algorithms.

Safety-Critical Assumptions:
1. Flat-Earth Equirectangular Projection: Approximates local tangent plane in ENU.
   Valid within a 10 km operational radius with spatial error < 0.1%.
2. Trajectory Linear Extrapolation: Short-term (<= 6.0s) velocity vector projection assumes
   constant linear velocity during the evaluation window.
3. 3D Separation: Horizontal conflict detection is combined with vertical altitude
   separation. If vertical clearance exceeds safe threshold, conflict is cleared.
4. Frame Alignment: Velocity components (vx, vy, vz) correspond to East, North, and Up
   in meters/second.
"""

from dataclasses import dataclass
import math
from typing import Optional, Tuple


@dataclass
class ConflictAssessment:
    """Detailed result of a forward trajectory conflict prediction."""
    conflict_detected: bool
    time_to_cpa: float = float('inf')
    distance_at_cpa: float = float('inf')
    current_separation: float = float('inf')
    horizontal_separation: float = float('inf')
    vertical_separation: float = float('inf')
    intersection_point: Optional[Tuple[float, float]] = None  # (latitude, longitude)
    reason: str = ""


def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the Euclidean ground distance in meters between two GPS coordinates.

    Args:
        lat1: Latitude of the first waypoint in degrees.
        lon1: Longitude of the first waypoint in degrees.
        lat2: Latitude of the second waypoint in degrees.
        lon2: Longitude of the second waypoint in degrees.

    Returns:
        Euclidean horizontal distance in meters.
    """
    if any(math.isnan(v) for v in (lat1, lon1, lat2, lon2)):
        return float('nan')
    dy = (lat2 - lat1) * 111139.0
    dx = (lon2 - lon1) * 111139.0 * math.cos(math.radians(lat1))
    return math.hypot(dx, dy)


def calculate_distance_3d(
    lat1: float, lon1: float, alt1: float,
    lat2: float, lon2: float, alt2: float
) -> float:
    """Calculate the full 3D Euclidean distance in meters between two GPS/altitude points."""
    h_dist = calculate_distance(lat1, lon1, lat2, lon2)
    v_dist = abs(alt2 - alt1)
    return math.hypot(h_dist, v_dist)


def lat_lon_to_xy(lat: float, lon: float, ref_lat: float, ref_lon: float) -> Tuple[float, float]:
    """Project GPS coordinates to a local ENU tangent plane in meters relative to a reference.

    Args:
        lat: Target latitude in degrees.
        lon: Target longitude in degrees.
        ref_lat: Tangent plane origin latitude in degrees.
        ref_lon: Tangent plane origin longitude in degrees.

    Returns:
        Tuple of (dx_east, dy_north) in meters relative to reference origin.
    """
    dy = (lat - ref_lat) * 111139.0
    dx = (lon - ref_lon) * 111139.0 * math.cos(math.radians(ref_lat))
    return dx, dy


def xy_to_lat_lon(ref_lat: float, ref_lon: float, dx_east: float, dy_north: float) -> Tuple[float, float]:
    """Convert local ENU offsets in meters back to geographic GPS coordinates.

    Args:
        ref_lat: Reference origin latitude in degrees.
        ref_lon: Reference origin longitude in degrees.
        dx_east: Offset East in meters.
        dy_north: Offset North in meters.

    Returns:
        Tuple of (target_lat, target_lon) in degrees.
    """
    d_lat = dy_north / 111139.0
    d_lon = dx_east / (111139.0 * math.cos(math.radians(ref_lat)))
    return ref_lat + d_lat, ref_lon + d_lon


def is_inside_conflict_zone(
    lat: float, lon: float, cz_lat: Optional[float], cz_lon: Optional[float], cz_radius: float
) -> bool:
    """Check whether a UAV is physically inside the designated spatial Conflict Zone (CZ).

    Args:
        lat: UAV current latitude.
        lon: UAV current longitude.
        cz_lat: Conflict Zone center latitude.
        cz_lon: Conflict Zone center longitude.
        cz_radius: Spatial radius of the Conflict Zone in meters.

    Returns:
        True if the UAV is inside or on the boundary of the Conflict Zone, False otherwise.
    """
    if cz_lat is None or cz_lon is None:
        return False
    dist = calculate_distance(lat, lon, cz_lat, cz_lon)
    if math.isnan(dist):
        return False
    return dist <= cz_radius


def has_cleared_intersection(
    lat: float, lon: float, vx: float, vy: float,
    int_lat: Optional[float], int_lon: Optional[float], cz_radius: float
) -> bool:
    """Verify that a priority UAV has fully traversed and cleared the intersection.

    A vehicle is certified clear if its distance to the intersection exceeds the
    Conflict Zone radius AND its velocity vector (or displacement) is directed outward
    from the intersection center.

    Args:
        lat: Current latitude of the priority UAV.
        lon: Current longitude of the priority UAV.
        vx: East velocity in m/s.
        vy: North velocity in m/s.
        int_lat: Intersection center latitude.
        int_lon: Intersection center longitude.
        cz_radius: Radius of the Conflict Zone in meters.

    Returns:
        True if the UAV has traversed through and is departing the zone, False otherwise.
    """
    if int_lat is None or int_lon is None:
        return True
    dist = calculate_distance(lat, lon, int_lat, int_lon)
    if math.isnan(dist):
        return False
    if dist <= cz_radius:
        return False

    # Compute vector from intersection center to UAV
    dx, dy = lat_lon_to_xy(lat, lon, int_lat, int_lon)
    outward_vel = dx * vx + dy * vy
    speed = math.hypot(vx, vy)
    if speed < 0.5:
        # At very low speed or hover outside CZ, sufficient distance confirms clearance
        return dist > (cz_radius + 5.0)
    return outward_vel > 0.0


def compute_ray_intersection(
    lat1: float, lon1: float, vx1: float, vy1: float,
    lat2: float, lon2: float, vx2: float, vy2: float
) -> Optional[Tuple[float, float]]:
    """Compute the geographic intersection point of two linear 2D velocity rays in forward time.

    Projects UAV positions onto a local ENU tangent plane centered at UAV 1,
    solves the 2x2 linear system for forward intersection (t1 > 0 and t2 > 0),
    and converts the resulting local coordinate back to latitude and longitude.

    Returns:
        Tuple (lat, lon) of the intersection point, or None if lines are parallel,
        collinear, or do not intersect in positive time.
    """
    speed1 = math.hypot(vx1, vy1)
    speed2 = math.hypot(vx2, vy2)
    if speed1 < 0.1 or speed2 < 0.1:
        return None

    # Origin at UAV 1: p1 = (0, 0), p2 = (dx, dy)
    dx2, dy2 = lat_lon_to_xy(lat2, lon2, lat1, lon1)

    # Intersection condition: (vx1 * t1, vy1 * t1) = (dx2 + vx2 * t2, dy2 + vy2 * t2)
    # [ vx1  -vx2 ] [ t1 ] = [ dx2 ]
    # [ vy1  -vy2 ] [ t2 ]   [ dy2 ]
    det = -vx1 * vy2 + vy1 * vx2
    if abs(det) < 1e-4:
        return None  # Parallel or collinear

    # Cramer's rule
    t1 = (-dx2 * vy2 + dy2 * vx2) / det
    t2 = (-dx2 * vy1 + dy2 * vx1) / det

    if t1 > 0.0 and t2 > 0.0:
        int_x = vx1 * t1
        int_y = vy1 * t1
        return xy_to_lat_lon(lat1, lon1, int_x, int_y)

    return None


def assess_conflict(
    uav1_state,
    uav2_state,
    safety_radius_meters: float = 15.0,
    prediction_horizon: float = 6.0,
    safe_vertical_separation_meters: float = 0.0
) -> ConflictAssessment:
    """Perform comprehensive 3D trajectory conflict assessment between two UAVs.

    Evaluates:
    1. Input sanitization (NaNs, uninitialized fixes, missing telemetry).
    2. Vertical separation clearance (if enabled, altitude separation eliminates collision risk).
    3. Ground stationary filtering (prevents false alarms on launch pads).
    4. Proximity safety net (immediate loss of horizontal separation).
    5. Analytical Time-to-Closest-Point-of-Approach (TCPA).
    6. Forward linear trajectory simulation.
    7. Analytical flight-path intersection projection.

    Args:
        uav1_state: Telemetry state of UAV 1 (UAVState message).
        uav2_state: Telemetry state of UAV 2 (UAVState message).
        safety_radius_meters: Minimum permissible horizontal separation distance.
        prediction_horizon: Baseline forward lookahead horizon in seconds.
        safe_vertical_separation_meters: Threshold for vertical deconfliction (0.0 to disable).

    Returns:
        ConflictAssessment object containing conflict status, CPA metrics, and reason.
    """
    lat1 = getattr(uav1_state, 'latitude', float('nan'))
    lon1 = getattr(uav1_state, 'longitude', float('nan'))
    lat2 = getattr(uav2_state, 'latitude', float('nan'))
    lon2 = getattr(uav2_state, 'longitude', float('nan'))
    alt1 = getattr(uav1_state, 'altitude', 0.0)
    alt2 = getattr(uav2_state, 'altitude', 0.0)

    # 1. Input Sanitization
    if any(math.isnan(v) for v in (lat1, lon1, lat2, lon2, alt1, alt2)):
        return ConflictAssessment(
            conflict_detected=False,
            reason="Invalid telemetry: NaN detected in coordinates or altitude."
        )

    if (lat1 == 0.0 and lon1 == 0.0) or (lat2 == 0.0 and lon2 == 0.0):
        return ConflictAssessment(
            conflict_detected=False,
            reason="Uninitialized coordinates (0.0, 0.0) ignored."
        )

    v1_x = getattr(uav1_state, 'velocity_x', 0.0)
    v1_y = getattr(uav1_state, 'velocity_y', 0.0)
    v2_x = getattr(uav2_state, 'velocity_x', 0.0)
    v2_y = getattr(uav2_state, 'velocity_y', 0.0)

    if any(math.isnan(v) for v in (v1_x, v1_y, v2_x, v2_y)):
        return ConflictAssessment(
            conflict_detected=False,
            reason="Invalid telemetry: NaN detected in velocity vectors."
        )

    # Calculate separations
    dy = (lat2 - lat1) * 111139.0
    dx = (lon2 - lon1) * 111139.0 * math.cos(math.radians(lat1))
    current_dist = math.hypot(dx, dy)
    v_sep = abs(alt2 - alt1)
    total_dist = math.hypot(current_dist, v_sep)

    # 2. Vertical Separation Check
    if safe_vertical_separation_meters > 0.0 and v_sep >= safe_vertical_separation_meters:
        return ConflictAssessment(
            conflict_detected=False,
            current_separation=total_dist,
            horizontal_separation=current_dist,
            vertical_separation=v_sep,
            reason=f"Safe vertical separation maintained ({v_sep:.1f}m >= {safe_vertical_separation_meters:.1f}m)."
        )

    speed1 = math.hypot(v1_x, v1_y)
    speed2 = math.hypot(v2_x, v2_y)

    # 3. Ground / Stationary Filter (both drones sitting on ground)
    if speed1 < 0.3 and speed2 < 0.3:
        if alt1 < 1.0 and alt2 < 1.0:
            return ConflictAssessment(
                conflict_detected=False,
                current_separation=total_dist,
                horizontal_separation=current_dist,
                vertical_separation=v_sep,
                reason="Both UAVs stationary on launch pads (alt < 1.0m, speed < 0.3m/s)."
            )
        # In airborne hover within safety radius
        if current_dist < safety_radius_meters:
            return ConflictAssessment(
                conflict_detected=True,
                time_to_cpa=0.0,
                distance_at_cpa=current_dist,
                current_separation=total_dist,
                horizontal_separation=current_dist,
                vertical_separation=v_sep,
                intersection_point=((lat1 + lat2) / 2.0, (lon1 + lon2) / 2.0),
                reason=f"Stationary proximity violation: horizontal separation {current_dist:.1f}m < {safety_radius_meters:.1f}m."
            )

    # Relative velocity of UAV 2 with respect to UAV 1
    rel_vx = v2_x - v1_x
    rel_vy = v2_y - v1_y
    rel_speed = math.hypot(rel_vx, rel_vy)

    # Rate of change of distance squared: d/dt (dist^2) = 2 * (dx * rel_vx + dy * rel_vy)
    dot_prod = dx * rel_vx + dy * rel_vy
    is_converging = dot_prod < -0.05

    # 4. Immediate Proximity Safety Net:
    # If already within safety radius and not flying apart rapidly
    if current_dist < safety_radius_meters:
        if dot_prod < 0.5:
            # Estimate intersection point
            int_pt = compute_ray_intersection(lat1, lon1, v1_x, v1_y, lat2, lon2, v2_x, v2_y)
            if int_pt is None:
                int_pt = ((lat1 + lat2) / 2.0, (lon1 + lon2) / 2.0)
            return ConflictAssessment(
                conflict_detected=True,
                time_to_cpa=0.0,
                distance_at_cpa=current_dist,
                current_separation=total_dist,
                horizontal_separation=current_dist,
                vertical_separation=v_sep,
                intersection_point=int_pt,
                reason=f"Immediate proximity violation: separation {current_dist:.1f}m < {safety_radius_meters:.1f}m."
            )

    # If vehicles are actively diverging, no future collision
    if not is_converging:
        return ConflictAssessment(
            conflict_detected=False,
            current_separation=total_dist,
            horizontal_separation=current_dist,
            vertical_separation=v_sep,
            reason="Trajectories are diverging (distance increasing)."
        )

    # 5. Dynamic Lookahead Horizon
    effective_horizon = prediction_horizon
    if rel_speed > 0.1:
        time_to_close = current_dist / rel_speed
        effective_horizon = max(prediction_horizon, min(35.0, time_to_close + 3.0))

    # 6. Analytical TCPA & CPA Calculation
    t_cpa = float('inf')
    d_cpa = current_dist
    if rel_speed > 0.05:
        t_cpa = -dot_prod / (rel_speed * rel_speed)
        if t_cpa > 0.0:
            cpa_dx = dx + rel_vx * t_cpa
            cpa_dy = dy + rel_vy * t_cpa
            d_cpa = math.hypot(cpa_dx, cpa_dy)

            if t_cpa <= effective_horizon and d_cpa < safety_radius_meters:
                int_pt = compute_ray_intersection(lat1, lon1, v1_x, v1_y, lat2, lon2, v2_x, v2_y)
                if int_pt is None:
                    int_pt = xy_to_lat_lon(lat1, lon1, v1_x * t_cpa, v1_y * t_cpa)

                return ConflictAssessment(
                    conflict_detected=True,
                    time_to_cpa=t_cpa,
                    distance_at_cpa=d_cpa,
                    current_separation=total_dist,
                    horizontal_separation=current_dist,
                    vertical_separation=v_sep,
                    intersection_point=int_pt,
                    reason=(
                        f"Converging trajectory conflict predicted via TCPA: "
                        f"CPA separation {d_cpa:.1f}m < {safety_radius_meters:.1f}m in {t_cpa:.1f}s."
                    )
                )

    # 7. Discrete forward trajectory simulation (step-by-step verification)
    steps = int(effective_horizon * 2)
    for step in range(1, steps + 1):
        t = step * 0.5
        fut_x1 = v1_x * t
        fut_y1 = v1_y * t

        fut_x2 = dx + (v2_x * t)
        fut_y2 = dy + (v2_y * t)

        fut_dist = math.hypot(fut_x2 - fut_x1, fut_y2 - fut_y1)
        if fut_dist < safety_radius_meters and fut_dist < current_dist:
            int_pt = compute_ray_intersection(lat1, lon1, v1_x, v1_y, lat2, lon2, v2_x, v2_y)
            if int_pt is None:
                int_pt = xy_to_lat_lon(lat1, lon1, fut_x1, fut_y1)

            return ConflictAssessment(
                conflict_detected=True,
                time_to_cpa=t,
                distance_at_cpa=fut_dist,
                current_separation=total_dist,
                horizontal_separation=current_dist,
                vertical_separation=v_sep,
                intersection_point=int_pt,
                reason=(
                    f"Trajectory intersection detected in forward simulation at t={t:.1f}s: "
                    f"projected separation {fut_dist:.1f}m < {safety_radius_meters:.1f}m."
                )
            )

    return ConflictAssessment(
        conflict_detected=False,
        time_to_cpa=t_cpa,
        distance_at_cpa=d_cpa,
        current_separation=total_dist,
        horizontal_separation=current_dist,
        vertical_separation=v_sep,
        reason="No conflict predicted within forward lookahead horizon."
    )


def predict_conflict(
    uav1_state,
    uav2_state,
    safety_radius_meters: float = 15.0,
    prediction_horizon: float = 6.0,
    safe_vertical_separation_meters: float = 0.0
) -> bool:
    """Predict whether two UAVs will enter a conflict condition.

    Convenience wrapper returning boolean conflict state for backward compatibility.
    See assess_conflict() for full diagnostics.
    """
    assessment = assess_conflict(
        uav1_state,
        uav2_state,
        safety_radius_meters=safety_radius_meters,
        prediction_horizon=prediction_horizon,
        safe_vertical_separation_meters=safe_vertical_separation_meters
    )
    return assessment.conflict_detected

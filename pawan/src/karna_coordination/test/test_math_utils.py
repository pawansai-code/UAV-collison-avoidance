"""
RudraYantramanav NIDAR Drone Software System
Package: karna_coordination
Test Suite: test_math_utils.py

Automated unit tests validating spatial mathematics, coordinate projections,
3D altitude deconfliction, analytical ray intersection, TCPA/CPA calculations,
and trajectory deconfliction predictions.
"""

import math
import pytest
from karna_interfaces.msg import UAVState
from karna_coordination.math_utils import (
    calculate_distance,
    calculate_distance_3d,
    lat_lon_to_xy,
    xy_to_lat_lon,
    is_inside_conflict_zone,
    has_cleared_intersection,
    compute_ray_intersection,
    assess_conflict,
    predict_conflict,
)


def create_mock_state(
    uav_id: str,
    lat: float,
    lon: float,
    alt: float,
    vx: float,
    vy: float,
    vz: float = 0.0
) -> UAVState:
    """Helper to synthesize a UAVState message for unit testing."""
    state = UAVState()
    state.uav_id = uav_id
    state.latitude = float(lat)
    state.longitude = float(lon)
    state.altitude = float(alt)
    state.velocity_x = float(vx)
    state.velocity_y = float(vy)
    state.velocity_z = float(vz)
    return state


class TestSpatialMath:
    """Tests for basic coordinate transformations and distance metrics."""

    def test_calculate_distance_identical_points(self):
        """Distance between identical coordinates must be zero."""
        dist = calculate_distance(47.397742, 8.545594, 47.397742, 8.545594)
        assert dist == pytest.approx(0.0, abs=1e-5)

    def test_calculate_distance_known_offset(self):
        """Distance for 111139m 1-degree latitude offset."""
        dist = calculate_distance(47.0, 8.0, 47.001, 8.0)
        assert dist == pytest.approx(111.139, abs=0.5)

    def test_calculate_distance_3d(self):
        """3D Euclidean distance combines horizontal and vertical separation."""
        # 30m horizontal, 40m vertical -> 50m hypotenuse
        lat1, lon1 = 47.0, 8.0
        lat2, lon2 = lat1 + (30.0 / 111139.0), lon1
        dist_3d = calculate_distance_3d(lat1, lon1, 10.0, lat2, lon2, 50.0)
        assert dist_3d == pytest.approx(50.0, abs=0.2)

    def test_lat_lon_to_xy_and_inverse(self):
        """Round-trip conversion between lat/lon and local ENU tangent plane."""
        ref_lat, ref_lon = 47.397742, 8.545594
        dx, dy = 35.5, -42.8
        target_lat, target_lon = xy_to_lat_lon(ref_lat, ref_lon, dx, dy)
        calc_dx, calc_dy = lat_lon_to_xy(target_lat, target_lon, ref_lat, ref_lon)
        assert calc_dx == pytest.approx(dx, abs=1e-4)
        assert calc_dy == pytest.approx(dy, abs=1e-4)


class TestRayIntersection:
    """Tests for analytical forward 2D ray intersection."""

    def test_perpendicular_intersecting_rays(self):
        """Two rays intersecting at (0, 40m) in 40s (1.0 m/s)."""
        ref_lat, ref_lon = 47.3980, 8.5460
        # UAV 1 at (0, 0) moving North (+y) at 1 m/s
        lat1, lon1 = ref_lat, ref_lon
        vx1, vy1 = 0.0, 1.0

        # UAV 2 at (40m, 40m) moving West (-x) at 1 m/s
        lat2, lon2 = xy_to_lat_lon(ref_lat, ref_lon, dx_east=40.0, dy_north=40.0)
        vx2, vy2 = -1.0, 0.0

        int_pt = compute_ray_intersection(lat1, lon1, vx1, vy1, lat2, lon2, vx2, vy2)
        assert int_pt is not None
        expected_lat, expected_lon = xy_to_lat_lon(ref_lat, ref_lon, dx_east=0.0, dy_north=40.0)
        dist_to_expected = calculate_distance(int_pt[0], int_pt[1], expected_lat, expected_lon)
        assert dist_to_expected < 0.1

    def test_parallel_rays_no_intersection(self):
        """Parallel rays heading North do not intersect."""
        ref_lat, ref_lon = 47.3980, 8.5460
        lat2, lon2 = xy_to_lat_lon(ref_lat, ref_lon, dx_east=30.0, dy_north=0.0)
        int_pt = compute_ray_intersection(ref_lat, ref_lon, 0.0, 2.0, lat2, lon2, 0.0, 2.0)
        assert int_pt is None

    def test_diverging_rays_no_forward_intersection(self):
        """Rays flying away from each other do not have positive-time intersection."""
        ref_lat, ref_lon = 47.3980, 8.5460
        lat2, lon2 = xy_to_lat_lon(ref_lat, ref_lon, dx_east=30.0, dy_north=0.0)
        # UAV 1 flies West (-x), UAV 2 flies East (+x)
        int_pt = compute_ray_intersection(ref_lat, ref_lon, -2.0, 0.0, lat2, lon2, 2.0, 0.0)
        assert int_pt is None


class TestConflictZoneMetrics:
    """Tests for spatial conflict zone boundaries and clearance."""

    def test_is_inside_conflict_zone_true(self):
        cz_lat, cz_lon = 47.398, 8.546
        assert is_inside_conflict_zone(47.398, 8.546, cz_lat, cz_lon, cz_radius=15.0)

    def test_is_inside_conflict_zone_false(self):
        cz_lat, cz_lon = 47.398, 8.546
        assert not is_inside_conflict_zone(cz_lat + 0.001, cz_lon, cz_lat, cz_lon, cz_radius=15.0)

    def test_has_cleared_intersection_inside_zone(self):
        cz_lat, cz_lon = 47.398, 8.546
        lat, lon = cz_lat + 0.00004, cz_lon
        cleared = has_cleared_intersection(lat, lon, vx=0.0, vy=5.0, int_lat=cz_lat, int_lon=cz_lon, cz_radius=15.0)
        assert not cleared

    def test_has_cleared_intersection_outside_and_departing(self):
        cz_lat, cz_lon = 47.398, 8.546
        lat = cz_lat + (30.0 / 111139.0)
        lon = cz_lon
        cleared = has_cleared_intersection(lat, lon, vx=0.0, vy=5.0, int_lat=cz_lat, int_lon=cz_lon, cz_radius=15.0)
        assert cleared

    def test_has_cleared_intersection_outside_but_approaching(self):
        cz_lat, cz_lon = 47.398, 8.546
        lat = cz_lat + (30.0 / 111139.0)
        lon = cz_lon
        cleared = has_cleared_intersection(lat, lon, vx=0.0, vy=-5.0, int_lat=cz_lat, int_lon=cz_lon, cz_radius=15.0)
        assert not cleared


class TestScenarioPredictions:
    """Direct validation of the user's required conflict prediction scenarios."""

    # Scenario 1: Two UAVs on non-conflicting paths (parallel or diverging)
    def test_scenario1_parallel_non_conflicting(self):
        """Parallel paths separated by 30m with safety radius 15m -> no conflict."""
        ref_lat, ref_lon = 47.3980, 8.5460
        u1 = create_mock_state("karna_01", lat=ref_lat, lon=ref_lon, alt=10.0, vx=0.0, vy=3.0)
        lat2, lon2 = xy_to_lat_lon(ref_lat, ref_lon, dx_east=30.0, dy_north=0.0)
        u2 = create_mock_state("karna_02", lat=lat2, lon=lon2, alt=10.0, vx=0.0, vy=3.0)

        assessment = assess_conflict(u1, u2, safety_radius_meters=15.0, prediction_horizon=6.0)
        assert not assessment.conflict_detected

    def test_scenario1_diverging_non_conflicting(self):
        """Diverging UAVs flying away from each other -> no conflict."""
        ref_lat, ref_lon = 47.3980, 8.5460
        u1 = create_mock_state("karna_01", lat=ref_lat, lon=ref_lon, alt=10.0, vx=-2.0, vy=0.0)
        lat2, lon2 = xy_to_lat_lon(ref_lat, ref_lon, dx_east=20.0, dy_north=0.0)
        u2 = create_mock_state("karna_02", lat=lat2, lon=lon2, alt=10.0, vx=2.0, vy=0.0)

        assessment = assess_conflict(u1, u2, safety_radius_meters=15.0, prediction_horizon=6.0)
        assert not assessment.conflict_detected
        assert "diverging" in assessment.reason.lower()

    # Scenario 2: Two UAVs approaching an intersection
    def test_scenario2_approaching_intersection_conflict(self):
        """Two UAVs converging toward a perpendicular crossing -> conflict detected."""
        ref_lat, ref_lon = 47.3980, 8.5460
        # u1 flying North at 1.0 m/s from (0, 20m) toward (0, 40m)
        lat1, lon1 = xy_to_lat_lon(ref_lat, ref_lon, dx_east=0.0, dy_north=20.0)
        u1 = create_mock_state("karna_01", lat=lat1, lon=lon1, alt=10.0, vx=0.0, vy=1.0)

        # u2 flying West at 1.0 m/s from (20m, 40m) toward (0, 40m)
        lat2, lon2 = xy_to_lat_lon(ref_lat, ref_lon, dx_east=20.0, dy_north=40.0)
        u2 = create_mock_state("karna_02", lat=lat2, lon=lon2, alt=10.0, vx=-1.0, vy=0.0)

        assessment = assess_conflict(u1, u2, safety_radius_meters=15.0, prediction_horizon=6.0)
        assert assessment.conflict_detected
        assert assessment.distance_at_cpa < 15.0
        assert assessment.time_to_cpa > 0.0

    # Scenario 4: One UAV stationary and one moving
    def test_scenario4_one_stationary_one_moving_collision_course(self):
        """Stationary airborne UAV directly in path of oncoming UAV -> conflict detected."""
        ref_lat, ref_lon = 47.3980, 8.5460
        # UAV 1 stationary in hover at (0, 30m)
        lat1, lon1 = xy_to_lat_lon(ref_lat, ref_lon, dx_east=0.0, dy_north=30.0)
        u1 = create_mock_state("karna_01", lat=lat1, lon=lon1, alt=10.0, vx=0.0, vy=0.0)

        # UAV 2 flying North toward (0, 30m) at 2 m/s from (0, 0)
        u2 = create_mock_state("karna_02", lat=ref_lat, lon=ref_lon, alt=10.0, vx=0.0, vy=2.0)

        assessment = assess_conflict(u1, u2, safety_radius_meters=15.0, prediction_horizon=6.0)
        assert assessment.conflict_detected
        assert assessment.distance_at_cpa < 15.0

    def test_scenario4_stationary_ground_pads_no_conflict(self):
        """Stationary drones on ground launch pads (alt < 1m, speed < 0.3) -> no false alarm."""
        ref_lat, ref_lon = 47.3980, 8.5460
        u1 = create_mock_state("karna_01", lat=ref_lat, lon=ref_lon, alt=0.2, vx=0.0, vy=0.0)
        lat2, lon2 = xy_to_lat_lon(ref_lat, ref_lon, dx_east=8.0, dy_north=0.0)
        u2 = create_mock_state("karna_02", lat=lat2, lon=lon2, alt=0.2, vx=0.0, vy=0.0)

        assert not predict_conflict(u1, u2, safety_radius_meters=15.0, prediction_horizon=6.0)

    # Scenario 7: Invalid or NaN telemetry
    def test_scenario7_nan_telemetry_rejected(self):
        """Telemetry containing NaNs must be rejected cleanly without exception."""
        ref_lat, ref_lon = 47.3980, 8.5460
        u1 = create_mock_state("karna_01", lat=float('nan'), lon=ref_lon, alt=10.0, vx=0.0, vy=2.0)
        u2 = create_mock_state("karna_02", lat=ref_lat, lon=ref_lon, alt=10.0, vx=0.0, vy=-2.0)

        assessment = assess_conflict(u1, u2, safety_radius_meters=15.0, prediction_horizon=6.0)
        assert not assessment.conflict_detected
        assert "nan" in assessment.reason.lower()

    def test_scenario7_uninitialized_zero_coords_rejected(self):
        """Coordinates at (0.0, 0.0) must be rejected."""
        u1 = create_mock_state("karna_01", lat=0.0, lon=0.0, alt=10.0, vx=0.0, vy=2.0)
        u2 = create_mock_state("karna_02", lat=47.398, lon=8.546, alt=10.0, vx=0.0, vy=-2.0)

        assessment = assess_conflict(u1, u2, safety_radius_meters=15.0, prediction_horizon=6.0)
        assert not assessment.conflict_detected
        assert "uninitialized" in assessment.reason.lower()

    # Scenario 13: UAVs at different altitudes (vertical separation)
    def test_scenario13_vertical_altitude_separation_clears_conflict(self):
        """UAVs intersecting in 2D but vertically separated by 20m with 10m safe margin -> no conflict."""
        ref_lat, ref_lon = 47.3980, 8.5460
        # Paths intersect directly in 2D, but u1 at 10m alt and u2 at 35m alt (v_sep = 25m)
        lat1, lon1 = xy_to_lat_lon(ref_lat, ref_lon, dx_east=0.0, dy_north=-10.0)
        u1 = create_mock_state("karna_01", lat=lat1, lon=lon1, alt=10.0, vx=0.0, vy=2.0)

        lat2, lon2 = xy_to_lat_lon(ref_lat, ref_lon, dx_east=0.0, dy_north=10.0)
        u2 = create_mock_state("karna_02", lat=lat2, lon=lon2, alt=35.0, vx=0.0, vy=-2.0)

        assessment = assess_conflict(
            u1, u2,
            safety_radius_meters=15.0,
            prediction_horizon=6.0,
            safe_vertical_separation_meters=10.0
        )
        assert not assessment.conflict_detected
        assert assessment.vertical_separation == 25.0
        assert "safe vertical separation" in assessment.reason.lower()

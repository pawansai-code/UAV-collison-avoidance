"""
RudraYantramanav NIDAR Drone Software System
Package: karna_coordination
Module: state_aggregator

Telemetry aggregation node that synthesizes asynchronous GPS fixes and ground velocity
vectors from individual MAVROS vehicle namespaces into a unified, synchronized stream
of UAVState messages on `/karna/vehicle_states`.

Follows strict telemetry verification:
- Independent GPS and velocity reception tracking.
- Rejection of invalid fixes (STATUS_NO_FIX, NaNs, zeros).
- Prioritization of primary ENU local velocity with secondary raw GPS and filtered numerical fallbacks.
- Outlier filtering against physical speed limits.
- Preservation of original sensor measurement timestamps.
"""

from dataclasses import dataclass, field
import math
from typing import Dict, List, Optional, Tuple

import rclpy
from rclpy.node import Node
from rclpy.qos import (
    HistoryPolicy,
    QoSProfile,
    ReliabilityPolicy,
    qos_profile_sensor_data,
)
from builtin_interfaces.msg import Time as TimeMsg
from sensor_msgs.msg import NavSatFix, NavSatStatus
from geometry_msgs.msg import TwistStamped
from karna_interfaces.msg import UAVState


@dataclass
class UAVTelemetryRecord:
    """Internal telemetry tracking record for a single vehicle."""
    uav_id: str
    has_valid_fix: bool = False
    latitude: float = 0.0
    longitude: float = 0.0
    altitude: float = 0.0
    velocity_x: float = 0.0
    velocity_y: float = 0.0
    velocity_z: float = 0.0
    heading: float = 0.0
    flight_state: str = "INITIALIZING"
    velocity_source: str = "NONE"

    last_gps_stamp: Optional[TimeMsg] = None
    last_gps_rx_time: float = 0.0
    last_vel_rx_time: float = 0.0
    last_direct_vel_rx_time: float = 0.0
    prev_gps_sample: Optional[Tuple[float, float, float]] = None  # (lat, lon, time_sec)


class StateAggregator(Node):
    """Telemetry aggregation engine for multi-UAV operations.

    Subscribes to global GPS fixes and true ground velocity vectors across all
    configured vehicle namespaces. Incorporates stale telemetry tracking to detect
    communication dropouts or sensor freezes early.
    """

    def __init__(self):
        super().__init__('state_aggregator')

        # Configurable Parameters
        self.declare_parameter('drones', ['karna_01', 'karna_02'])
        self.declare_parameter('stale_threshold_sec', 2.5)
        self.declare_parameter('publish_rate_hz', 10.0)
        self.declare_parameter('max_plausible_speed_mps', 25.0)

        self.drones: List[str] = [
            str(d).lower().strip() for d in self.get_parameter('drones').value
        ]
        self.stale_threshold = float(self.get_parameter('stale_threshold_sec').value)
        self.publish_rate = float(self.get_parameter('publish_rate_hz').value)
        self.max_plausible_speed = float(self.get_parameter('max_plausible_speed_mps').value)

        # QoS Profiles
        std_reliable_qos = QoSProfile(
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
            reliability=ReliabilityPolicy.RELIABLE
        )

        # Publisher for coordinated state stream
        self.publisher = self.create_publisher(UAVState, '/karna/vehicle_states', std_reliable_qos)

        self.records: Dict[str, UAVTelemetryRecord] = {}
        self.first_fix_logged: Dict[str, bool] = {}
        self.first_vel_logged: Dict[str, bool] = {}
        self.subs = []

        for drone in self.drones:
            self.records[drone] = UAVTelemetryRecord(uav_id=drone)
            self.first_fix_logged[drone] = False
            self.first_vel_logged[drone] = False

            # 1. GPS Fix Subscription (NavSatFix, sensor data QoS)
            gps_sub = self.create_subscription(
                NavSatFix,
                f'/{drone}/mavros/global_position/global',
                lambda msg, d=drone: self.gps_callback(msg, d),
                qos_profile_sensor_data
            )

            # 2. Primary Velocity Subscription: local ENU frame (TwistStamped, reliable QoS)
            vel_sub_local = self.create_subscription(
                TwistStamped,
                f'/{drone}/mavros/local_position/velocity_local',
                lambda msg, d=drone: self.local_vel_callback(msg, d),
                std_reliable_qos
            )

            # 3. Secondary Velocity Subscription: GPS raw velocity fallback (sensor data QoS)
            vel_sub_gps = self.create_subscription(
                TwistStamped,
                f'/{drone}/mavros/global_position/raw/gps_vel',
                lambda msg, d=drone: self.gps_vel_callback(msg, d),
                qos_profile_sensor_data
            )

            self.subs.extend([gps_sub, vel_sub_local, vel_sub_gps])

        # State publishing timer
        timer_period = 1.0 / max(1.0, self.publish_rate)
        self.timer = self.create_timer(timer_period, self.publish_states)

        self.get_logger().info(
            f"[StateAggregator] Initialized for fleet {self.drones} at {self.publish_rate:.1f}Hz. "
            f"Stale Threshold: {self.stale_threshold:.1f}s, Max Speed: {self.max_plausible_speed:.1f}m/s"
        )

    def _now_seconds(self) -> float:
        """Return monotonic ROS clock time in seconds."""
        return self.get_clock().now().nanoseconds / 1e9

    def gps_callback(self, msg: NavSatFix, drone_id: str):
        """Process incoming GPS fix with strict sanitization and numerical velocity fallback."""
        rec = self.records[drone_id]
        now = self._now_seconds()

        # 1. Validate GPS fix quality
        if msg.status.status < NavSatStatus.STATUS_FIX:
            return

        lat = msg.latitude
        lon = msg.longitude
        alt = msg.altitude

        # Guard against NaNs and uninitialized zero coordinates
        if any(math.isnan(v) for v in (lat, lon, alt)):
            return
        if lat == 0.0 and lon == 0.0:
            return

        if not self.first_fix_logged[drone_id]:
            self.first_fix_logged[drone_id] = True
            self.get_logger().info(
                f"[StateAggregator] First valid GPS fix received for [{drone_id}]: "
                f"lat={lat:.6f}, lon={lon:.6f}, alt={alt:.1f}m"
            )

        # 2. GPS-derived velocity fallback if direct velocity stream is absent (>0.5s)
        if rec.prev_gps_sample is not None and (now - rec.last_direct_vel_rx_time) > 0.5:
            prev_lat, prev_lon, prev_t = rec.prev_gps_sample
            dt = now - prev_t
            if 0.05 <= dt <= 1.0:
                d_north = (lat - prev_lat) * 111139.0
                d_east = (lon - prev_lon) * 111139.0 * math.cos(math.radians(lat))
                cand_vx = d_east / dt
                cand_vy = d_north / dt
                cand_speed = math.hypot(cand_vx, cand_vy)

                # Filter out implausible GPS velocity jumps
                if cand_speed <= self.max_plausible_speed:
                    # Low-pass filter with previous velocity
                    rec.velocity_x = 0.6 * cand_vx + 0.4 * rec.velocity_x
                    rec.velocity_y = 0.6 * cand_vy + 0.4 * rec.velocity_y
                    rec.velocity_source = "NUMERICAL_GPS"
                    rec.last_vel_rx_time = now
                else:
                    self.get_logger().warn(
                        f"[StateAggregator] Rejected GPS velocity jump on [{drone_id}]: "
                        f"{cand_speed:.1f} m/s exceeds max {self.max_plausible_speed:.1f} m/s",
                        throttle_duration_sec=3.0
                    )

        rec.prev_gps_sample = (lat, lon, now)
        rec.latitude = lat
        rec.longitude = lon
        rec.altitude = alt
        rec.has_valid_fix = True
        rec.last_gps_rx_time = now
        rec.last_gps_stamp = msg.header.stamp

    def local_vel_callback(self, msg: TwistStamped, drone_id: str):
        """Update linear velocity components in ENU map frame from MAVROS."""
        rec = self.records[drone_id]
        vx = msg.twist.linear.x
        vy = msg.twist.linear.y
        vz = msg.twist.linear.z

        if any(math.isnan(v) for v in (vx, vy, vz)):
            return

        now = self._now_seconds()
        rec.velocity_x = vx
        rec.velocity_y = vy
        rec.velocity_z = vz
        rec.velocity_source = "DIRECT_LOCAL"
        rec.last_direct_vel_rx_time = now
        rec.last_vel_rx_time = now

        if not self.first_vel_logged[drone_id]:
            self.first_vel_logged[drone_id] = True
            speed = math.hypot(vx, vy)
            self.get_logger().info(
                f"[StateAggregator] First valid local velocity for [{drone_id}]: "
                f"speed={speed:.1f}m/s (vx={vx:.2f}, vy={vy:.2f}, vz={vz:.2f})"
            )

    def gps_vel_callback(self, msg: TwistStamped, drone_id: str):
        """Secondary GPS raw velocity callback used strictly if local velocity is unavailable."""
        rec = self.records[drone_id]
        now = self._now_seconds()

        # Only use raw GPS velocity if primary local velocity has not updated in >0.5s
        if (now - rec.last_direct_vel_rx_time) <= 0.5:
            return

        vx = msg.twist.linear.x
        vy = msg.twist.linear.y
        vz = msg.twist.linear.z

        if any(math.isnan(v) for v in (vx, vy, vz)):
            return

        rec.velocity_x = vx
        rec.velocity_y = vy
        rec.velocity_z = vz
        rec.velocity_source = "DIRECT_GPS"
        rec.last_vel_rx_time = now

    def publish_states(self):
        """Publish aggregated state messages and assert telemetry freshness."""
        now = self._now_seconds()
        current_ros_time = self.get_clock().now().to_msg()

        for drone_id, rec in self.records.items():
            # Never publish uninitialized placeholder state
            if not rec.has_valid_fix:
                self.get_logger().info(
                    f"[StateAggregator] Awaiting first valid GPS lock for [{drone_id}]...",
                    throttle_duration_sec=4.0
                )
                continue

            gps_age = now - rec.last_gps_rx_time
            vel_age = now - rec.last_vel_rx_time if rec.last_vel_rx_time > 0.0 else 999.0

            is_gps_stale = gps_age > self.stale_threshold
            is_vel_stale = vel_age > self.stale_threshold

            if is_gps_stale:
                rec.flight_state = "STALE_GPS"
                self.get_logger().warn(
                    f"[StateAggregator] GPS dropout on [{drone_id}]! No fix for {gps_age:.1f}s",
                    throttle_duration_sec=3.0
                )
            elif is_vel_stale:
                rec.flight_state = "STALE_VELOCITY"
                self.get_logger().warn(
                    f"[StateAggregator] Velocity dropout on [{drone_id}]! No velocity for {vel_age:.1f}s",
                    throttle_duration_sec=3.0
                )
            else:
                rec.flight_state = f"HEALTHY_{rec.velocity_source}"

            msg = UAVState()
            msg.uav_id = drone_id

            # Preserve original sensor measurement timestamp when available; otherwise use current ROS time
            if rec.last_gps_stamp and not (rec.last_gps_stamp.sec == 0 and rec.last_gps_stamp.nanosec == 0):
                msg.timestamp = rec.last_gps_stamp
            else:
                msg.timestamp = current_ros_time

            msg.latitude = rec.latitude
            msg.longitude = rec.longitude
            msg.altitude = rec.altitude
            msg.velocity_x = rec.velocity_x
            msg.velocity_y = rec.velocity_y
            msg.velocity_z = rec.velocity_z
            msg.heading = math.degrees(math.atan2(rec.velocity_y, rec.velocity_x)) % 360.0
            msg.flight_state = rec.flight_state

            self.publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = StateAggregator()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

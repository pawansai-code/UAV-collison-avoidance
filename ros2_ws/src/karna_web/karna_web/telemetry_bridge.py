#!/usr/bin/env python3


import math

import rclpy
from rclpy.node import Node
from rclpy.qos import (
    QoSProfile,
    ReliabilityPolicy,
    HistoryPolicy
)

from karna_interfaces.msg import DroneTelemetry
from sensor_msgs.msg import NavSatFix, BatteryState, Imu
from mavros_msgs.msg import State, HomePosition, RadioStatus
from std_msgs.msg import UInt8, UInt64


class TelemetryBridge(Node):

    def __init__(self):
        super().__init__("telemetry_bridge")

        # ==========================================
        # Frontend publisher
        # ==========================================

        self.drone_telemetry_publisher_ = self.create_publisher(
            DroneTelemetry,
            "web/telemetry",
            10
        )

        # ==========================================
        # MAVROS QoS
        # ==========================================

        mavros_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )

        # ==========================================
        # MAVROS subscriptions
        # ==========================================

        self.global_position_subscriber_ = self.create_subscription(
            NavSatFix,
            "mavros/global_position/raw/fix",
            self.global_position_callback,
            mavros_qos
        )

        self.home_position_subscriber_ = self.create_subscription(
            HomePosition,
            "mavros/home_position/home",
            self.home_position_callback,
            mavros_qos
        )

        self.satellites_subscriber_ = self.create_subscription(
            UInt64,
            "mavros/global_position/raw/satellites",
            self.satellites_callback,
            mavros_qos
        )

        self.attitude_subscriber_ = self.create_subscription(
            Imu,
            "mavros/imu/data",
            self.attitude_callback,
            mavros_qos
        )

        self.vehicle_status_subscriber_ = self.create_subscription(
            State,
            "mavros/state",
            self.vehicle_status_callback,
            10
        )

        self.battery_subscriber_ = self.create_subscription(
            BatteryState,
            "mavros/battery",
            self.battery_callback,
            mavros_qos
        )

        self.kits_remaining_subscriber_ = self.create_subscription(
            UInt8,
            "/payload/kits_remaining",
            self.kits_remaining_callback,
            10
        )

        self.radio_status_subscriber_ = self.create_subscription(
            RadioStatus,
            "mavros/radio_status",
            self.radio_status_callback,
            mavros_qos
        )

        # ==========================================
        # Internal telemetry state
        # ==========================================

        # Home location (updated from MAVROS HomePosition topic)
        self.home_latitude_ = 0.0
        self.home_longitude_ = 0.0
        self.home_altitude_ = 0.0

        # Current GPS
        self.latitude_ = 0.0
        self.longitude_ = 0.0
        self.altitude_ = 0.0
        self.satellites_ = 0

        self.roll_ = 0.0
        self.pitch_ = 0.0
        self.yaw_ = 0.0

        self.battery_voltage_ = 0.0
        self.battery_remaining_ = 0.0

        self.armed_ = False
        self.flight_mode_ = "UNKNOWN"
        self.connected_ = False
        self.survival_kits_remaining_ = 5

        # Radio Status & Link Quality State
        self.rssi_ = 0
        self.remrssi_ = 0
        self.noise_ = 0
        self.remnoise_ = 0
        self.rxerrors_ = 0
        self.fixed_errors_ = 0
        self.txbuf_ = 100
        self.rssi_dbm_ = 0.0
        self.remrssi_dbm_ = 0.0
        self.radio_status_received_ = False
        self.last_radio_status_time_ = 0.0

        # Rate and packet error metrics
        self.last_rxerrors_ = 0
        self.radio_packets_window_ = 0
        self.errors_window_ = 0
        self.packet_loss_pct_ = 0.0

        # Incoming MAVROS telemetry rate measurement
        self.telemetry_msg_count_ = 0
        self.last_rate_calc_time_ = self.get_clock().now().nanoseconds / 1e9
        self.measured_telemetry_hz_ = 0.0

        # Calculated link metrics
        self.snr_ = 0.0
        self.signal_quality_ = 0.0
        self.link_health_ = 0.0

        # ==========================================
        # Frontend publishing frequency (throttled to 2-5 Hz)
        # ==========================================

        self.declare_parameter("telemetry_rate_hz", 4.0)
        self.telemetry_rate_hz_ = float(self.get_parameter("telemetry_rate_hz").value)
        publish_period = 1.0 / max(0.5, self.telemetry_rate_hz_)

        self.timer_ = self.create_timer(
            publish_period,
            self.publish_telemetry
        )

        self.get_logger().info(
            f"Telemetry Bridge started with publishing rate: {self.telemetry_rate_hz_:.1f} Hz ({publish_period:.3f}s interval)."
        )

    # ==============================================
    # MAVROS callbacks
    # ==============================================

    def global_position_callback(
        self,
        msg: NavSatFix
    ):
        self.latitude_ = msg.latitude
        self.longitude_ = msg.longitude
        self.altitude_ = msg.altitude

    def home_position_callback(
        self,
        msg: HomePosition
    ):
        self.home_latitude_ = msg.geo.latitude
        self.home_longitude_ = msg.geo.longitude
        self.home_altitude_ = msg.geo.altitude

    def satellites_callback(
        self,
        msg: UInt64
    ):
        self.satellites_ = int(msg.data)

    def attitude_callback(
        self,
        msg: Imu
    ):
        # Convert quaternion (msg.orientation) → roll/pitch/yaw
        q = msg.orientation
        sinr_cosp = 2.0 * (q.w * q.x + q.y * q.z)
        cosr_cosp = 1.0 - 2.0 * (q.x * q.x + q.y * q.y)
        self.roll_ = math.degrees(math.atan2(sinr_cosp, cosr_cosp))

        sinp = 2.0 * (q.w * q.y - q.z * q.x)
        if abs(sinp) >= 1:
            self.pitch_ = math.degrees(math.copysign(math.pi / 2, sinp))
        else:
            self.pitch_ = math.degrees(math.asin(sinp))

        siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
        cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
        self.yaw_ = math.degrees(math.atan2(siny_cosp, cosy_cosp))

    def vehicle_status_callback(
        self,
        msg: State
    ):
        # Count vehicle status as primary telemetry packet if radio_status is not active
        if not self.radio_status_received_:
            self.telemetry_msg_count_ += 1

        self.armed_ = msg.armed
        self.flight_mode_ = msg.mode
        self.connected_ = msg.connected

    def battery_callback(
        self,
        msg: BatteryState
    ):
        if msg.voltage >= 0.0:
            self.battery_voltage_ = msg.voltage

        if msg.percentage >= 0.0:
            self.battery_remaining_ = msg.percentage * 100.0

    def radio_status_callback(
        self,
        msg: RadioStatus
    ):
        now = self.get_clock().now().nanoseconds / 1e9
        self.radio_status_received_ = True
        self.last_radio_status_time_ = now

        self.rssi_ = int(msg.rssi)
        self.remrssi_ = int(msg.remrssi)
        self.noise_ = int(msg.noise)
        self.remnoise_ = int(msg.remnoise)
        self.txbuf_ = int(msg.txbuf)
        self.rssi_dbm_ = float(msg.rssi_dbm)
        self.remrssi_dbm_ = float(msg.remrssi_dbm)

        # Track error rate
        rxerr = int(msg.rxerrors)
        delta_err = max(0, rxerr - self.last_rxerrors_)
        self.last_rxerrors_ = rxerr
        self.errors_window_ += delta_err
        self.radio_packets_window_ += 1
        self.telemetry_msg_count_ += 1

    def kits_remaining_callback(self, msg: UInt8):
        self.survival_kits_remaining_ = int(msg.data)

    @staticmethod
    def calculate_signal_quality(snr: float) -> float:
        """
        Maps SNR (dB) to a continuous 0-100% link quality percentage.
        Thresholds:
          SNR >= 40 dB -> 100%
          SNR >= 30 dB -> 80% - 100%
          SNR >= 20 dB -> 60% - 80%
          SNR >= 10 dB -> 40% - 60%
          SNR >= 5 dB  -> 20% - 40%
          SNR > 0 dB   -> 0% - 20%
          SNR <= 0 dB  -> 0%
        """
        if snr >= 40.0:
            return 100.0
        elif snr >= 30.0:
            return 80.0 + (snr - 30.0) * (20.0 / 10.0)
        elif snr >= 20.0:
            return 60.0 + (snr - 20.0) * (20.0 / 10.0)
        elif snr >= 10.0:
            return 40.0 + (snr - 10.0) * (20.0 / 10.0)
        elif snr >= 5.0:
            return 20.0 + (snr - 5.0) * (20.0 / 5.0)
        elif snr > 0.0:
            return (snr / 5.0) * 20.0
        else:
            return 0.0

    def update_link_diagnostics(self):
        now = self.get_clock().now().nanoseconds / 1e9
        dt = now - self.last_rate_calc_time_

        if dt >= 1.0:
            # Measure actual incoming message rate
            self.measured_telemetry_hz_ = float(self.telemetry_msg_count_ / dt)
            self.telemetry_msg_count_ = 0

            # Measure packet loss percentage
            total_packets = self.radio_packets_window_ + self.errors_window_
            if total_packets > 0:
                self.packet_loss_pct_ = float((self.errors_window_ / total_packets) * 100.0)
            else:
                self.packet_loss_pct_ = 0.0

            self.errors_window_ = 0
            self.radio_packets_window_ = 0
            self.last_rate_calc_time_ = now

        # Check if radio status is active (within last 3.0 seconds)
        radio_active = self.radio_status_received_ and (now - self.last_radio_status_time_ <= 3.0)

        if radio_active:
            # SNR = RSSI - Noise
            self.snr_ = float(self.rssi_ - self.noise_)
            self.signal_quality_ = self.calculate_signal_quality(self.snr_)
        else:
            # Fallback when radio_status is not publishing (Wi-Fi, Direct UDP, or Sim)
            if self.connected_:
                rate_factor = min(1.0, max(0.1, self.measured_telemetry_hz_ / 20.0))
                self.snr_ = float(25.0 * rate_factor)
                self.signal_quality_ = self.calculate_signal_quality(self.snr_)
                self.packet_loss_pct_ = 0.0 if rate_factor >= 0.5 else 2.5
            else:
                self.snr_ = 0.0
                self.signal_quality_ = 0.0
                self.packet_loss_pct_ = 100.0

        # Composite Link Health calculation:
        # LinkHealth = w1 * (SignalQuality) + w2 * (1 - PacketLoss) + w3 * (UpdateRate / TargetRate)
        if not self.connected_:
            self.link_health_ = 0.0
        else:
            w1 = 0.40
            w2 = 0.35
            w3 = 0.25
            target_hz = getattr(self, "telemetry_rate_hz_", 4.0)
            norm_signal = self.signal_quality_ / 100.0
            norm_packet_success = max(0.0, 1.0 - (self.packet_loss_pct_ / 100.0))
            norm_rate = min(1.0, max(0.0, self.measured_telemetry_hz_ / target_hz))

            self.link_health_ = float(
                (w1 * norm_signal + w2 * norm_packet_success + w3 * norm_rate) * 100.0
            )

    def publish_telemetry(self):
        self.update_link_diagnostics()

        # Native DroneTelemetry message
        drone_msg = DroneTelemetry()
        drone_msg.battery_percentage = float(self.battery_remaining_)
        drone_msg.battery_voltage = float(self.battery_voltage_)
        drone_msg.gps_satellites = int(self.satellites_)
        drone_msg.speed_mps = 0.0
        drone_msg.roll = float(self.roll_)
        drone_msg.pitch = float(self.pitch_)
        drone_msg.yaw = float(self.yaw_)
        drone_msg.armed = bool(self.armed_)
        drone_msg.flight_mode = str(self.flight_mode_)
        drone_msg.fcu_connected = bool(self.connected_)
        drone_msg.survival_kits_remaining = int(self.survival_kits_remaining_)
        drone_msg.current_waypoint_index = 0
        drone_msg.total_waypoints = 0

        # Measured telemetry rate (Hz)
        drone_msg.telemetry_hz = float(round(self.measured_telemetry_hz_, 1))

        # Radio signal strength, quality, and health
        drone_msg.link_quality = float(round(self.signal_quality_, 1))
        drone_msg.link_health = float(round(self.link_health_, 1))
        drone_msg.rssi = int(self.rssi_)
        drone_msg.remrssi = int(self.remrssi_)
        drone_msg.noise = int(self.noise_)
        drone_msg.remnoise = int(self.remnoise_)
        drone_msg.snr = float(round(self.snr_, 1))
        drone_msg.rssi_dbm = float(round(self.rssi_dbm_, 1))
        drone_msg.remrssi_dbm = float(round(self.remrssi_dbm_, 1))
        drone_msg.packet_loss_pct = float(round(self.packet_loss_pct_, 2))
        drone_msg.txbuf = float(self.txbuf_)
        drone_msg.radio_status_available = bool(self.radio_status_received_)

        drone_msg.current_location.latitude = float(self.latitude_)
        drone_msg.current_location.longitude = float(self.longitude_)
        drone_msg.current_location.altitude = float(self.altitude_)

        drone_msg.home_location.latitude = float(self.home_latitude_)
        drone_msg.home_location.longitude = float(self.home_longitude_)
        drone_msg.home_location.altitude = float(self.home_altitude_)

        self.drone_telemetry_publisher_.publish(drone_msg)


def main(args=None):

    try:

        rclpy.init(args=args)

        node = TelemetryBridge()

        rclpy.spin(node)

        node.destroy_node()

        rclpy.shutdown()

    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
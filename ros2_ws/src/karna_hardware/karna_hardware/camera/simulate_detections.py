#!/usr/bin/env python3

import math
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import (
    QoSProfile,
    ReliabilityPolicy,
    HistoryPolicy,
)

from karna_interfaces.msg import Detection, DetectionArray, DroneTelemetry, DronePose
from sensor_msgs.msg import NavSatFix, Imu


class SimulateDetections(Node):
    """
    Simulates ML object detection bounding boxes moving across the camera frame
    and attaches synchronized drone GPS location and 3D orientation (roll, pitch, yaw).
    """

    def __init__(self):
        super().__init__("simulate_detections")

        # Declare parameters11
        self.declare_parameter("topic", "camera/detections")
        self.declare_parameter("fps", 10.0)
        self.declare_parameter("class_name", "survivor")
        self.declare_parameter("confidence_base", 0.94)
        self.declare_parameter("multi_target", True)
        self.declare_parameter("default_latitude", 12.9716)
        self.declare_parameter("default_longitude", 77.5946)
        self.declare_parameter("default_altitude", 30.0)

        self.topic_name_ = str(self.get_parameter("topic").value)
        self.fps_ = float(self.get_parameter("fps").value)
        self.class_name_ = str(self.get_parameter("class_name").value)
        self.confidence_base_ = float(self.get_parameter("confidence_base").value)
        self.multi_target_ = bool(self.get_parameter("multi_target").value)

        # State tracking: Drone Location & 3D Orientation
        self.current_latitude_ = float(self.get_parameter("default_latitude").value)
        self.current_longitude_ = float(self.get_parameter("default_longitude").value)
        self.current_altitude_ = float(self.get_parameter("default_altitude").value)
        self.current_roll_ = 0.0
        self.current_pitch_ = 0.0
        self.current_yaw_ = 0.0

        # MAVROS Best Effort QoS
        mavros_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
        )

        # 1. Primary telemetry subscription (web/telemetry from telemetry_bridge)
        self.telemetry_sub_ = self.create_subscription(
            DroneTelemetry,
            "web/telemetry",
            self.telemetry_callback,
            10,
        )

        # 2. Fallback subscriptions directly to MAVROS
        self.navsat_sub_ = self.create_subscription(
            NavSatFix,
            "mavros/global_position/raw/fix",
            self.navsat_callback,
            mavros_qos,
        )

        self.imu_sub_ = self.create_subscription(
            Imu,
            "mavros/imu/data",
            self.imu_callback,
            mavros_qos,
        )

        # Publisher for DetectionArray
        self.publisher_ = self.create_publisher(
            DetectionArray,
            self.topic_name_,
            10,
        )

        self.start_time_ = time.time()

        # Timer loop for simulated detections
        timer_period = 1.0 / max(1.0, self.fps_)
        self.timer_ = self.create_timer(timer_period, self.publish_detections)

        self.get_logger().info(
            f"Simulated Detections Node started. Publishing on '{self.topic_name_}' at {self.fps_:.1f} FPS."
        )

    def telemetry_callback(self, msg: DroneTelemetry):
        """Update synchronized drone pose from standard DroneTelemetry."""
        if msg.current_location:
            self.current_latitude_ = float(msg.current_location.latitude)
            self.current_longitude_ = float(msg.current_location.longitude)
            self.current_altitude_ = float(msg.current_location.altitude)
        self.current_roll_ = float(msg.roll)
        self.current_pitch_ = float(msg.pitch)
        self.current_yaw_ = float(msg.yaw)

    def navsat_callback(self, msg: NavSatFix):
        """Fallback GPS position update if web/telemetry is not running."""
        if not math.isnan(msg.latitude) and not math.isnan(msg.longitude):
            self.current_latitude_ = float(msg.latitude)
            self.current_longitude_ = float(msg.longitude)
            self.current_altitude_ = float(msg.altitude)

    def imu_callback(self, msg: Imu):
        """Fallback 3D orientation update from IMU quaternion."""
        q = msg.orientation
        sinr_cosp = 2.0 * (q.w * q.x + q.y * q.z)
        cosr_cosp = 1.0 - 2.0 * (q.x * q.x + q.y * q.y)
        self.current_roll_ = math.degrees(math.atan2(sinr_cosp, cosr_cosp))

        sinp = 2.0 * (q.w * q.y - q.z * q.x)
        if abs(sinp) >= 1.0:
            self.current_pitch_ = math.degrees(math.copysign(math.pi / 2, sinp))
        else:
            self.current_pitch_ = math.degrees(math.asin(sinp))

        siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
        cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
        self.current_yaw_ = math.degrees(math.atan2(siny_cosp, cosy_cosp))

    def publish_detections(self):
        """Generates dynamic moving bounding boxes and publishes DetectionArray."""
        t = time.time() - self.start_time_

        # Primary Target: Smooth moving trajectory across the camera frame
        # Center coordinates (cx, cy) in normalized 0.0 - 1.0
        w1 = 0.14 + 0.02 * math.sin(t * 0.4)
        h1 = 0.20 + 0.03 * math.cos(t * 0.4)

        # Smooth Lissajous curve with wander
        cx1 = 0.50 + 0.28 * math.sin(t * 0.5) + 0.07 * math.sin(t * 1.1)
        cy1 = 0.50 + 0.22 * math.cos(t * 0.4) + 0.05 * math.cos(t * 0.9)

        # Convert center to top-left normalized (x, y)
        x1 = max(0.04, min(1.0 - w1 - 0.04, cx1 - w1 / 2.0))
        y1 = max(0.04, min(1.0 - h1 - 0.04, cy1 - h1 / 2.0))

        # Micro-fluctuation in confidence mimicking real detector (e.g. 0.91 - 0.97)
        conf1 = max(0.80, min(0.99, self.confidence_base_ + 0.03 * math.sin(t * 1.5)))

        det1 = Detection()
        det1.class_name = self.class_name_
        det1.confidence = float(conf1)
        det1.x = float(x1)
        det1.y = float(y1)
        det1.width = float(w1)
        det1.height = float(h1)

        detections_list = [det1]

        # Optional secondary target: slightly smaller target moving in an elliptical path
        if self.multi_target_:
            w2 = 0.10 + 0.015 * math.sin(t * 0.7)
            h2 = 0.14 + 0.02 * math.cos(t * 0.7)

            cx2 = 0.50 + 0.32 * math.cos(t * 0.35 + 1.5)
            cy2 = 0.50 + 0.26 * math.sin(t * 0.55 + 0.8)

            x2 = max(0.04, min(1.0 - w2 - 0.04, cx2 - w2 / 2.0))
            y2 = max(0.04, min(1.0 - h2 - 0.04, cy2 - h2 / 2.0))
            conf2 = max(0.75, min(0.96, 0.88 + 0.04 * math.cos(t * 1.2)))

            det2 = Detection()
            det2.class_name = "person"
            det2.confidence = float(conf2)
            det2.x = float(x2)
            det2.y = float(y2)
            det2.width = float(w2)
            det2.height = float(h2)
            detections_list.append(det2)

        # Assemble DetectionArray message
        array_msg = DetectionArray()
        # Epoch millisecond timestamp
        array_msg.timestamp = int(self.get_clock().now().nanoseconds / 1_000_000)
        array_msg.detections = detections_list

        # Drone frame location & 3D orientation (nested DronePose)
        pose = DronePose()
        pose.latitude = float(self.current_latitude_)
        pose.longitude = float(self.current_longitude_)
        pose.altitude = float(self.current_altitude_)
        pose.roll = float(self.current_roll_)
        pose.pitch = float(self.current_pitch_)
        pose.yaw = float(self.current_yaw_)
        array_msg.drone_pose = pose

        self.publisher_.publish(array_msg)


def main(args=None):
    rclpy.init(args=args)
    node = SimulateDetections()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

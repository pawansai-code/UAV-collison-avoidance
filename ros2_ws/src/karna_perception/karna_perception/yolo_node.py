
import math
import os
import tempfile
import time
from collections import deque
from pathlib import Path
from threading import Lock, Thread

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import Image, Imu, NavSatFix
import torch
from ultralytics import YOLO
import yaml

from ament_index_python.packages import get_package_share_directory
from karna_interfaces.msg import Detection, DetectionArray, DronePose


class YoloDetectionNode(Node):
    def __init__(self) -> None:
        super().__init__("yolo_detection")

        self.declare_parameter("image_topic", "camera/image_raw")
        self.declare_parameter("detections_topic", "detections")
        self.declare_parameter(
            "global_position_topic", "mavros/global_position/raw/fix"
        )
        self.declare_parameter("imu_topic", "mavros/imu/data")
        self.declare_parameter("model_path", "")
        self.declare_parameter("tracker", "")
        self.declare_parameter("confidence", 0.15)
        self.declare_parameter("image_size", 960)
        self.declare_parameter("device", "auto")
        self.declare_parameter("track_timeout", 3.0)

        self.tracker_runtime_path_ = ""

        # Resolve package asset directories and drone identifier.
        package_share = Path(get_package_share_directory("karna_perception"))
        self.weights_dir_ = package_share / "weights"
        self.config_dir_ = package_share / "config"
        ns = self.get_namespace().strip("/")
        self.drone_id_ = ns.split("/")[-1] if ns else "default"

        # Validate detection hyperparameters.
        self.confidence_ = float(self.get_parameter("confidence").value)
        self.image_size_ = int(self.get_parameter("image_size").value)
        self.track_timeout_ = float(self.get_parameter("track_timeout").value)
        if not 0.0 <= self.confidence_ <= 1.0:
            raise ValueError("confidence must be between 0.0 and 1.0")
        if self.image_size_ <= 0:
            raise ValueError("image_size must be greater than zero")
        if self.track_timeout_ < 0.0:
            raise ValueError("track_timeout cannot be negative")

        # Select compute device (CUDA with automatic CPU fallback).
        requested_device = str(self.get_parameter("device").value).strip()
        self.device_ = (
            ("cuda:0" if torch.cuda.is_available() else "cpu")
            if requested_device == "auto"
            else requested_device
        )

        # Resolve YOLO model and tracker configuration files.
        model_param = str(self.get_parameter("model_path").value)
        self.model_path_ = str(self.resolve_asset_path_(
            model_param, "yolo26s.pt", self.weights_dir_, "YOLO detection model"
        ))

        tracker_param = str(self.get_parameter("tracker").value)
        tracker_candidate = self.resolve_asset_path_(
            tracker_param,
            "botsort_reid.yaml",
            self.config_dir_,
            "BoT-SORT configuration",
        )

        # Configure tracker runtime and inject absolute ReID model path.
        self.tracker_runtime_path_ = self.setup_tracker_config_(
            tracker_candidate
        )
        self.tracker_ = self.tracker_runtime_path_

        # Initialize YOLO detection model.
        self.model_ = YOLO(self.model_path_)
        self.model_.to(self.device_)

        # Internal state tracking and thread locks.
        self.frame_queue_ = deque(maxlen=1)
        self.queue_lock_ = Lock()
        self.track_lock_ = Lock()
        self.pose_lock_ = Lock()
        self.drone_pose_ = DronePose()
        self.running_ = True
        self.track_ids_: dict[int, tuple[int, float]] = {}
        self.next_track_id_ = 1

        # Resolve topic names.
        image_topic = str(self.get_parameter("image_topic").value)
        detections_topic = str(self.get_parameter("detections_topic").value)
        global_pos_topic = str(
            self.get_parameter("global_position_topic").value
        )
        imu_topic = str(self.get_parameter("imu_topic").value)

        # Setup publishers and subscriptions.
        self.detection_pub_ = self.create_publisher(
            DetectionArray, detections_topic, 10
        )
        self.image_sub_ = self.create_subscription(
            Image, image_topic, self.image_callback_, 1
        )

        mavros_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
        )
        self.global_position_sub_ = self.create_subscription(
            NavSatFix,
            global_pos_topic,
            self.global_position_callback_,
            mavros_qos,
        )
        self.imu_sub_ = self.create_subscription(
            Imu, imu_topic, self.imu_callback_, mavros_qos
        )

        # Start background inference worker thread.
        self.worker_ = Thread(
            target=self.inference_loop_,
            name=f"{self.drone_id_}_yolo_inference",
            daemon=True,
        )
        self.worker_.start()

        # Log initialized parameters.
        self.get_logger().info(f"Drone ID: {self.drone_id_}")
        self.get_logger().info(f"Namespace: {self.get_namespace()}")
        self.get_logger().info(f"Model: {self.model_path_}")
        self.get_logger().info(f"Device: {self.device_}")
        self.get_logger().info(f"Tracker config: {tracker_candidate}")
        self.get_logger().info(f"Tracker runtime: {self.tracker_}")
        self.get_logger().info(f"ReID model: {self.reid_model_path_}")
        self.get_logger().info(f"Image topic: {image_topic}")
        self.get_logger().info(f"Detections topic: {detections_topic}")
        self.get_logger().info(f"Global position topic: {global_pos_topic}")
        self.get_logger().info(f"IMU topic: {imu_topic}")

    @staticmethod
    def resolve_asset_path_(
        param_value: str, default_name: str, base_dir: Path, desc: str
    ) -> Path:
        # Resolve an asset path from parameter or default directory.
        val = param_value.strip()
        if val:
            candidate = Path(val).expanduser()
            if not candidate.is_absolute() and not candidate.is_file():
                candidate = base_dir / candidate.name
        else:
            candidate = base_dir / default_name

        resolved = candidate.resolve()
        if not resolved.is_file():
            raise FileNotFoundError(f"{desc} not found: {resolved}")
        return resolved

    def setup_tracker_config_(self, tracker_candidate: Path) -> str:
        # Load BoT-SORT YAML and ensure valid configuration.
        with tracker_candidate.open("r", encoding="utf-8") as file:
            tracker_config = yaml.safe_load(file)

        if not isinstance(tracker_config, dict):
            raise ValueError(
                f"Invalid BoT-SORT configuration: {tracker_candidate}"
            )
        if tracker_config.get("tracker_type") != "botsort":
            raise ValueError(
                f"Expected tracker_type: botsort in {tracker_candidate}"
            )

        # Resolve ReID ONNX model if enabled.
        self.reid_model_path_ = (
            self.weights_dir_ / "yolo26s-reid.onnx"
        ).resolve()

        if tracker_config.get("with_reid", False):
            if not self.reid_model_path_.is_file():
                raise FileNotFoundError(
                    f"BoT-SORT ReID model not found: {self.reid_model_path_}"
                )
            tracker_config["model"] = str(self.reid_model_path_)

        # Create temporary runtime YAML with resolved absolute paths.
        temp_file = tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".yaml",
            prefix="karna_botsort_",
            delete=False,
            encoding="utf-8",
        )
        try:
            yaml.safe_dump(tracker_config, temp_file, sort_keys=False)
        except Exception:
            temp_file.close()
            os.unlink(temp_file.name)
            raise
        else:
            temp_file.close()

        return temp_file.name

    def image_callback_(self, msg: Image) -> None:
        # Replace any queued frame to minimize inference latency.
        with self.queue_lock_:
            self.frame_queue_.clear()
            self.frame_queue_.append(msg)

    def global_position_callback_(self, msg: NavSatFix) -> None:
        if not math.isnan(msg.latitude) and not math.isnan(msg.longitude):
            with self.pose_lock_:
                self.drone_pose_.latitude = float(msg.latitude)
                self.drone_pose_.longitude = float(msg.longitude)
                if not math.isnan(msg.altitude):
                    self.drone_pose_.altitude = float(msg.altitude)

    def imu_callback_(self, msg: Imu) -> None:
        q = msg.orientation
        roll, pitch, yaw = self.quaternion_to_euler_(
            q.x, q.y, q.z, q.w
        )
        with self.pose_lock_:
            self.drone_pose_.roll = float(roll)
            self.drone_pose_.pitch = float(pitch)
            self.drone_pose_.yaw = float(yaw)

    @staticmethod
    def quaternion_to_euler_(
        x: float, y: float, z: float, w: float
    ) -> tuple[float, float, float]:
        # Convert orientation quaternion to Euler angles (degrees).
        sinr_cosp = 2.0 * (w * x + y * z)
        cosr_cosp = 1.0 - 2.0 * (x * x + y * y)
        roll = math.degrees(math.atan2(sinr_cosp, cosr_cosp))

        sinp = 2.0 * (w * y - z * x)
        if abs(sinp) >= 1.0:
            pitch = math.degrees(math.copysign(math.pi / 2.0, sinp))
        else:
            pitch = math.degrees(math.asin(sinp))

        siny_cosp = 2.0 * (w * z + x * y)
        cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
        yaw = math.degrees(math.atan2(siny_cosp, cosy_cosp))

        return roll, pitch, yaw

    def get_current_pose_(self) -> DronePose:
        with self.pose_lock_:
            pose = DronePose()
            pose.latitude = self.drone_pose_.latitude
            pose.longitude = self.drone_pose_.longitude
            pose.altitude = self.drone_pose_.altitude
            pose.roll = self.drone_pose_.roll
            pose.pitch = self.drone_pose_.pitch
            pose.yaw = self.drone_pose_.yaw
            return pose

    @staticmethod
    def image_to_bgr_(msg: Image) -> np.ndarray:
        if msg.encoding not in ("bgr8", "rgb8"):
            raise ValueError(
                f"Unsupported image encoding: {msg.encoding}"
            )

        if msg.height <= 0 or msg.width <= 0:
            raise ValueError(
                f"Invalid image dimensions: {msg.width}x{msg.height}"
            )

        if msg.step < msg.width * 3:
            raise ValueError(
                f"Invalid image step={msg.step} for width={msg.width}"
            )

        raw = np.frombuffer(msg.data, dtype=np.uint8)
        required_size = msg.height * msg.step

        if raw.size < required_size:
            raise ValueError(
                f"Image data too short: {raw.size} < {required_size}"
            )

        rows = raw[:required_size].reshape(
            msg.height, msg.step
        )
        image = rows[:, :msg.width * 3].reshape(
            msg.height, msg.width, 3
        )

        if msg.encoding == "rgb8":
            image = cv2.cvtColor(
                image, cv2.COLOR_RGB2BGR
            )

        return np.ascontiguousarray(image)

    def get_global_track_id_(
        self,
        raw_id: int,
        now: float,
    ) -> int:
        with self.track_lock_:
            expired_ids = [
                key
                for key, (_, last_seen) in self.track_ids_.items()
                if now - last_seen > self.track_timeout_
            ]

            for key in expired_ids:
                del self.track_ids_[key]

            if raw_id not in self.track_ids_:
                assigned_id = self.next_track_id_
                self.next_track_id_ += 1
                self.track_ids_[raw_id] = (assigned_id, now)
            else:
                assigned_id, _ = self.track_ids_[raw_id]
                self.track_ids_[raw_id] = (assigned_id, now)

            return self.track_ids_[raw_id][0]

    def inference_loop_(self) -> None:
        while self.running_ and rclpy.ok():
            with self.queue_lock_:
                msg = (
                    self.frame_queue_.popleft()
                    if self.frame_queue_
                    else None
                )

            if msg is None:
                time.sleep(0.005)
                continue

            try:
                frame = self.image_to_bgr_(msg)

                results = self.model_.track(
                    source=frame,
                    persist=True,
                    tracker=self.tracker_,
                    classes=[0],
                    conf=self.confidence_,
                    imgsz=self.image_size_,
                    device=self.device_,
                    verbose=False,
                )

                if not self.running_ or not rclpy.ok():
                    break

                output = DetectionArray()
                output.timestamp = (
                    msg.header.stamp.sec * 1_000_000_000
                    + msg.header.stamp.nanosec
                )

                output.drone_pose = self.get_current_pose_()

                now = time.monotonic()
                boxes = results[0].boxes if results else None

                if boxes is not None:
                    for box in boxes:
                        xywh = box.xywhn[0].cpu().tolist()

                        detection = Detection()
                        detection.class_name = "person"
                        detection.confidence = float(
                            box.conf[0].item()
                        )
                        detection.x = float(xywh[0])
                        detection.y = float(xywh[1])
                        detection.width = float(xywh[2])
                        detection.height = float(xywh[3])

                        if box.id is not None:
                            raw_id = int(box.id[0].item())
                            track_id = self.get_global_track_id_(
                                raw_id, now
                            )

                            detection.track_id = track_id
                            detection.has_track_id = True
                            detection.global_track_id = (
                                f"{self.drone_id_}:{track_id}"
                            )
                        else:
                            detection.track_id = 0
                            detection.has_track_id = False
                            detection.global_track_id = ""

                        output.detections.append(detection)

                if self.running_ and rclpy.ok():
                    self.detection_pub_.publish(output)

            except Exception as exc:
                if self.running_ and rclpy.ok():
                    self.get_logger().error(
                        f"Inference failed: {exc}"
                    )

    def destroy_node(self) -> bool:
        # Stop inference before destroying ROS publishers.
        self.running_ = False

        with self.queue_lock_:
            self.frame_queue_.clear()

        worker = getattr(self, "worker_", None)
        if worker is not None and worker.is_alive():
            worker.join()

        # Remove the temporary tracker YAML.
        if self.tracker_runtime_path_:
            try:
                os.unlink(self.tracker_runtime_path_)
            except FileNotFoundError:
                pass
            self.tracker_runtime_path_ = ""

        return super().destroy_node()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = None

    try:
        node = YoloDetectionNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()

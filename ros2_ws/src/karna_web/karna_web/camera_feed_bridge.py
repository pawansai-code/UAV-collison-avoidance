#!/usr/bin/env python3

import cv2

import rclpy
from rclpy.node import Node

from sensor_msgs.msg import Image, CompressedImage
from cv_bridge import CvBridge


class CameraCompressor(Node):

    def __init__(self):
        super().__init__("camera_feed_bridge")

        self.declare_parameter("camera_topic", "camera/image_raw")
        self.declare_parameter("compressed_topic", "web/camera/feed")
        self.declare_parameter("jpeg_quality", 20)
        self.declare_parameter("fps_limit", 10.0)

        camera_topic = self.get_parameter("camera_topic").value
        compressed_topic = self.get_parameter("compressed_topic").value
        self.jpeg_quality_ = self.get_parameter("jpeg_quality").value
        self.fps_limit_ = float(self.get_parameter("fps_limit").value)
        self.min_frame_interval_ = 1.0 / max(1.0, self.fps_limit_)
        self.last_publish_time_ = 0.0

        self.bridge_ = CvBridge()

        self.subscription_ = self.create_subscription(
            Image,
            camera_topic,
            self.image_callback,
            10
        )

        self.publisher_ = self.create_publisher(
            CompressedImage,
            compressed_topic,
            10
        )

        self.get_logger().info(
            f"Compressing '{camera_topic}' → "
            f"'{compressed_topic}' (max {self.fps_limit_:.1f} FPS, quality {self.jpeg_quality_})"
        )

    def image_callback(self, msg):
        now = self.get_clock().now().nanoseconds / 1e9
        if now - self.last_publish_time_ < self.min_frame_interval_ - 0.005:
            return  # Throttle to prevent rosbridge write queue saturation
        self.last_publish_time_ = now

        try:
            frame = self.bridge_.imgmsg_to_cv2(msg, desired_encoding="bgr8")

            success, encoded = cv2.imencode(".jpg", frame,[
                cv2.IMWRITE_JPEG_QUALITY,
                self.jpeg_quality_
            ])

            if not success:
                self.get_logger().error(
                    "Failed to encode image as JPEG"
                )
                return

            compressed_msg = CompressedImage()

            compressed_msg.header = msg.header
            compressed_msg.format = "jpeg"
            compressed_msg.data = encoded.tobytes()

            self.publisher_.publish(compressed_msg)

        except Exception as error:
            self.get_logger().error(
                f"Failed to compress image: {error}"
            )


def main(args=None):

    rclpy.init(args=args)

    node = CameraCompressor()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
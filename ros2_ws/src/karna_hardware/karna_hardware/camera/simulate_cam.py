#!/usr/bin/env python3

import cv2, os

import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image
from ament_index_python.packages import get_package_share_directory


class SimulateCam(Node):

    def __init__(self):
        super().__init__("simulate_cam")

        package_share_directory = get_package_share_directory("karna_hardware")
        video_path = os.path.join(
            package_share_directory,
            "assets",
            "simulated_camera.mp4",
        )

        self.declare_parameter("video_path", video_path)
        self.declare_parameter("topic", "camera/image_raw")
        self.declare_parameter("loop_video", True)
        self.declare_parameter("fps", 10.0)

        self.video_path_ = self.get_parameter("video_path").value
        self.topic_ = self.get_parameter("topic").value
        self.loop_video_ = self.get_parameter("loop_video").value
        self.fps_ = float(self.get_parameter("fps").value)

        if not self.video_path_:
            raise ValueError("Set the 'video_path' parameter to an MP4 file.")

        self.publisher_ = self.create_publisher(Image, self.topic_, 10)
        self.bridge_ = CvBridge()
        self.capture_ = cv2.VideoCapture(self.video_path_)
        self.timer_ = self.create_timer(1.0 / max(1.0, self.fps_), self.publish_frame)

        if not self.capture_.isOpened():
            raise RuntimeError(f"Could not open video: {self.video_path_}")

        self.get_logger().info(
            "Simulated Camera has been started."
        )
        self.get_logger().info(
            f"Publishing video frames at {self.fps_:.1f} FPS on '{self.topic_}'"
        )

    def publish_frame(self):
        success, frame = self.capture_.read()

        if not success:
            if not self.loop_video_:
                self.get_logger().info("Video finished.")
                self.timer_.cancel()
                return

            self.capture_.set(cv2.CAP_PROP_POS_FRAMES, 0)
            success, frame = self.capture_.read()

            if not success:
                self.get_logger().error("Could not restart video playback.")
                self.timer_.cancel()
                return

        image_msg = self.bridge_.cv2_to_imgmsg(frame, encoding="bgr8")
        image_msg.header.stamp = self.get_clock().now().to_msg()
        image_msg.header.frame_id = "simulated_camera"

        self.publisher_.publish(image_msg)

    def destroy_node(self):
        if hasattr(self, "capture_"):
            self.capture_.release()

        super().destroy_node()


def main(args=None):

    try:

        rclpy.init(args=args)

        node = SimulateCam()

        rclpy.spin(node)

        node.destroy_node()

        rclpy.shutdown()

    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
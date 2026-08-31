import * as ROSLIB from "roslib";

import ros from "./ros";
import type { CameraFrame } from "../types/camera";

const cameraTopic = new ROSLIB.Topic({
  ros,
  name: "/camera/image_raw/compressed",
  messageType: "sensor_msgs/msg/CompressedImage",
});

export function subscribeCamera(
  callback: (frame: CameraFrame) => void
): () => void {

  const handler = (message: unknown) => {
    try {
      if (
        typeof message !== "object" ||
        message === null ||
        !("data" in message) ||
        typeof message.data !== "string"
      ) {
        throw new Error("Camera message has invalid data");
      }

      const format =
        "format" in message && typeof message.format === "string"
          ? message.format
          : "jpeg";

      const frame: CameraFrame = {
        data: message.data,
        format,
      };

      callback(frame);

    } catch (error) {
      console.error("Invalid camera message:", error);
    }
  };

  cameraTopic.subscribe(handler);

  // Return cleanup function
  return () => {
    cameraTopic.unsubscribe(handler);
  };
}
import * as ROSLIB from "roslib";

import ros from "../ros";
import { buildRosName } from "../helper/names";
import type { CameraFrame } from "../../types/camera";

export function subscribeCamera(
  namespace: string,
  callback: (frame: CameraFrame) => void
): () => void {

  const cameraTopic = new ROSLIB.Topic({
    ros,
    name: buildRosName(
      namespace,
      "web/camera/feed"
    ),
    messageType: "sensor_msgs/msg/CompressedImage",
  });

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
        "format" in message &&
        typeof message.format === "string"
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

  return () => {
    cameraTopic.unsubscribe(handler);
  };
}
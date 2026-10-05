import * as ROSLIB from "roslib";

import ros from "../ros";
import { buildRosName } from "../helper/names";
import type { DetectionArray } from "../../types/detection";

/**
 * Subscribe to ML detection bounding boxes for a specific drone namespace.
 * Topic: /<namespace>/camera/detections
 */
export function subscribeDetections(
  namespace: string,
  callback: (detections: DetectionArray) => void
): () => void {
  const topicName = buildRosName(namespace, "camera/detections");

  const detectionsTopic = new ROSLIB.Topic({
    ros,
    name: topicName,
    messageType: "karna_interfaces/msg/DetectionArray",
    throttle_rate: 200,
    queue_length: 1,
  });

  const handler = (message: unknown) => {
    try {
      if (typeof message !== "object" || message === null) {
        return;
      }
      callback(message as DetectionArray);
    } catch (error) {
      console.error(`Invalid DetectionArray on ${topicName}:`, error);
    }
  };

  detectionsTopic.subscribe(handler);

  return () => {
    detectionsTopic.unsubscribe(handler);
  };
}

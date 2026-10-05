import * as ROSLIB from "roslib";

import ros from "../ros";
import { buildRosName } from "../helper/names";
import type { DroneTelemetry } from "../../types/telemetry";

/**
 * Subscribe to native DroneTelemetry messages for a specific drone namespace.
 * Topic: /<namespace>/web/telemetry
 */
export function subscribeDroneTelemetry(
  namespace: string,
  callback: (telemetry: DroneTelemetry) => void
): () => void {
  const topicName = buildRosName(namespace, "web/telemetry");

  const telemetryTopic = new ROSLIB.Topic({
    ros,
    name: topicName,
    messageType: "karna_interfaces/msg/DroneTelemetry",
    throttle_rate: 250, // 4 Hz (250 ms) - Prevents websocket saturation
    queue_length: 1,    // Never buffer obsolete telemetry
  });

  const handler = (message: unknown) => {
    try {
      if (typeof message !== "object" || message === null) {
        return;
      }
      callback(message as DroneTelemetry);
    } catch (error) {
      console.error(`Invalid DroneTelemetry on ${topicName}:`, error);
    }
  };

  telemetryTopic.subscribe(handler);

  return () => {
    telemetryTopic.unsubscribe(handler);
  };
}
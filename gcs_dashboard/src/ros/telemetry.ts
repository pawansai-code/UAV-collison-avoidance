import * as ROSLIB from "roslib";
import ros from "./ros";
import type { Telemetry } from "../types/telemetry";

const telemetryTopic = new ROSLIB.Topic({
  ros,
  name: "/web/telemetry",
  messageType: "std_msgs/msg/String",
});

export function subscribeTelemetry(
  callback: (telemetry: Telemetry) => void
): () => void {

  const handler = (message: unknown) => {
    try {
      if (
        typeof message !== "object" ||
        message === null ||
        !("data" in message) ||
        typeof message.data !== "string"
      ) {
        throw new Error("Telemetry message has invalid data");
      }

      const telemetry = JSON.parse(message.data) as Telemetry;

      callback(telemetry);
    } catch (error) {
      console.error("Invalid telemetry message:", error);
    }
  };

  telemetryTopic.subscribe(handler);

  // Return cleanup function
  return () => {
    telemetryTopic.unsubscribe(handler);
  };
}
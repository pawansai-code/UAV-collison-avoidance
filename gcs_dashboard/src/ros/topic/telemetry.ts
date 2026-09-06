import * as ROSLIB from "roslib";

import ros from "../ros";
import { buildRosName } from "../helper/names";
import type { Telemetry } from "../../types/telemetry";

export function subscribeTelemetry(
  namespace: string,
  callback: (telemetry: Telemetry) => void
): () => void {

  const telemetryTopic = new ROSLIB.Topic({
    ros,
    name: buildRosName(
      namespace,
      "web/telemetry"
    ),
    messageType: "std_msgs/msg/String",
  });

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

      const telemetry = JSON.parse(
        message.data
      ) as Telemetry;

      callback(telemetry);

    } catch (error) {
      console.error(
        "Invalid telemetry message:",
        error
      );
    }
  };

  telemetryTopic.subscribe(handler);
  
  return () => {
    telemetryTopic.unsubscribe(handler);
  };
}
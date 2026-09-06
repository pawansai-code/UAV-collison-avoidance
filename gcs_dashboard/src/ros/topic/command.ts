import * as ROSLIB from "roslib";

import ros from "../ros";
import { buildRosName } from "../helper/names";

export function sendCommand(
  namespace: string,
  command: string,
  data: Record<string, unknown> = {}
): void {

  const commandTopic = new ROSLIB.Topic({
    ros,
    name: buildRosName(
      namespace,
      "web/command"
    ),
    messageType: "std_msgs/msg/String",
  });

  const message = {
    data: JSON.stringify({
      command,
      ...data,
    }),
  };

  commandTopic.publish(message);
}
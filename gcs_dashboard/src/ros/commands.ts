import * as ROSLIB from "roslib";
import ros from "./ros";

const commandTopic = new ROSLIB.Topic({
  ros,
  name: "/web/command",
  messageType: "std_msgs/msg/String",
});

export function sendCommand(
  command: string,
  data: Record<string, unknown> = {}
): void {

  const message = {
    data: JSON.stringify({
      command,
      ...data,
    }),
  };

  commandTopic.publish(message);
}
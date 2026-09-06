import * as ROSLIB from "roslib";

import ros from "../../ros";

export interface ActionConfig {
  serverName: string;
  actionName: string;
}

export function createActionClient(
  config: ActionConfig
): ROSLIB.ActionClient {

  return new ROSLIB.ActionClient({
    ros,

    serverName:
      config.serverName,

    actionName:
      config.actionName,
  });
}
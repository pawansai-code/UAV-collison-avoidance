import * as ROSLIB from "roslib";

import { createActionClient } from "../core/actionClient";
import { buildRosName } from "../../helper/names";
import type {
  MissionGoal,
  MissionFeedback,
  MissionResult,
  MissionCallbacks,
} from "../../../types/mission";

const ACTION_NAME = "karna_interfaces/action/Mission";

export function startMission(
  namespace: string = "",
  goal: MissionGoal,
  callbacks: MissionCallbacks = {}
): () => void {
  const serverName = namespace ? buildRosName(namespace, "/mission") : "/mission";

  const actionClient = createActionClient({
    serverName,
    actionName: ACTION_NAME,
  });

  const missionGoal = new ROSLIB.Goal({
    actionClient,
    goalMessage: goal,
  });

  missionGoal.on("feedback", (feedback: unknown) => {
    callbacks.onFeedback?.(feedback as MissionFeedback);
  });

  missionGoal.on("result", (result: unknown) => {
    callbacks.onResult?.(result as MissionResult);
  });

  missionGoal.send();

  return () => {
    missionGoal.cancel();
  };
}
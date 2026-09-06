import * as ROSLIB from "roslib";

import {
  createActionClient,
} from "../core/actionClient";

import { 
  buildRosName 
} from '../../helper/names';

import type {
  MissionGoal,
  MissionFeedback,
  MissionResult,
  MissionCallbacks,
} from "./types";

export function startMission(
  namespace: string,
  goal: MissionGoal,
  callbacks: MissionCallbacks = {}
): () => void {

  const actionClient =
    createActionClient({
      serverName: buildRosName(namespace, '/mission'),
      actionName: "nidar_interfaces/action/Mission",
    });

  const missionGoal =
    new ROSLIB.Goal({
      actionClient,
      goalMessage: goal,
    });

  missionGoal.on(
    "feedback",
    (feedback: unknown) => {

      callbacks.onFeedback?.(
        feedback as MissionFeedback
      );
    }
  );

  missionGoal.on(
    "result",
    (result: unknown) => {

      callbacks.onResult?.(
        result as MissionResult
      );
    }
  );

  missionGoal.send();

  return () => {
    missionGoal.cancel();
  };
}
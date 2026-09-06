import * as ROSLIB from "roslib";

import {
  createActionClient,
} from "../core/actionClient";

import type {
  LandGoal,
  LandFeedback,
  LandResult,
  LandCallbacks,
} from "./types";

export function startLand(
  namespace: string,
  goal: LandGoal,
  callbacks: LandCallbacks = {}
): () => void {

  const actionClient =
    createActionClient({
      serverName:
        `${namespace}/land`,

      actionName:
        "nidar_interfaces/action/Land",
    });

  const landGoal =
    new ROSLIB.Goal({
      actionClient,

      goalMessage: goal,
    });

  landGoal.on(
    "feedback",
    (feedback: unknown) => {

      callbacks.onFeedback?.(
        feedback as LandFeedback
      );
    }
  );

  landGoal.on(
    "result",
    (result: unknown) => {

      callbacks.onResult?.(
        result as LandResult
      );
    }
  );

  landGoal.send();

  return () => {
    landGoal.cancel();
  };
}
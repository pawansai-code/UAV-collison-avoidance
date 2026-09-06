import * as ROSLIB from "roslib";

import {
  createActionClient,
} from "../core/actionClient";

import type {
  TakeoffGoal,
  TakeoffFeedback,
  TakeoffResult,
  TakeoffCallbacks,
} from "./types";

export function startTakeoff(
  namespace: string,
  goal: TakeoffGoal,
  callbacks: TakeoffCallbacks = {}
): () => void {

  const actionClient =
    createActionClient({
      serverName:
        `${namespace}/takeoff`,

      actionName:
        "nidar_interfaces/action/Takeoff",
    });

  const takeoffGoal =
    new ROSLIB.Goal({
      actionClient,

      goalMessage: goal,
    });

  takeoffGoal.on(
    "feedback",
    (feedback: unknown) => {

      callbacks.onFeedback?.(
        feedback as TakeoffFeedback
      );
    }
  );

  takeoffGoal.on(
    "result",
    (result: unknown) => {

      callbacks.onResult?.(
        result as TakeoffResult
      );
    }
  );

  takeoffGoal.send();

  return () => {
    takeoffGoal.cancel();
  };
}
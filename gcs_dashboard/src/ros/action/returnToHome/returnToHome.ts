import * as ROSLIB from "roslib";

import { createActionClient } from "../core/actionClient";
import { buildRosName } from "../../helper/names";
import type {
  ReturnToHomeGoal,
  ReturnToHomeFeedback,
  ReturnToHomeResult,
  ReturnToHomeCallbacks,
} from "./types";

export const RETURN_TO_HOME_ACTION_NAME = "karna_interfaces/action/ReturnToHome";

/**
 * Initiates the Return To Home (RTH) action for a given drone namespace or global server.
 * Returns a cancel function to abort the RTH goal.
 */
export function startReturnToHome(
  namespace: string = "",
  goal: ReturnToHomeGoal = {},
  callbacks: ReturnToHomeCallbacks = {}
): () => void {
  const serverName = namespace ? buildRosName(namespace, "/return_to_home") : "/return_to_home";

  const actionClient = createActionClient({
    serverName,
    actionName: RETURN_TO_HOME_ACTION_NAME,
  });

  const rthGoal = new ROSLIB.Goal({
    actionClient,
    goalMessage: goal,
  });

  rthGoal.on("feedback", (feedback: unknown) => {
    callbacks.onFeedback?.(feedback as ReturnToHomeFeedback);
  });

  rthGoal.on("result", (result: unknown) => {
    callbacks.onResult?.(result as ReturnToHomeResult);
  });

  rthGoal.send();

  return () => {
    rthGoal.cancel();
  };
}

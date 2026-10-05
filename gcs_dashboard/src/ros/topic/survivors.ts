import * as ROSLIB from "roslib";

import ros from "../ros";
import type { SurvivorList } from "../../types/survivor";

const SURVIVORS_TOPIC = "/mission/survivors";
const SURVIVORS_TYPE = "karna_interfaces/msg/SurvivorList";

/**
 * Subscribe to global survivor geotags.
 * Topic: /mission/survivors
 */
export function subscribeSurvivors(
  callback: (survivorList: SurvivorList) => void
): () => void {
  const topic = new ROSLIB.Topic({
    ros,
    name: SURVIVORS_TOPIC,
    messageType: SURVIVORS_TYPE,
  });

  const handler = (message: unknown) => {
    try {
      if (typeof message !== "object" || message === null) {
        return;
      }
      callback(message as SurvivorList);
    } catch (error) {
      console.error(`Invalid SurvivorList on ${SURVIVORS_TOPIC}:`, error);
    }
  };

  topic.subscribe(handler);

  return () => {
    topic.unsubscribe(handler);
  };
}

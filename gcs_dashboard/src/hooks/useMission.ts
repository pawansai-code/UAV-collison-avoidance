import { useCallback, useEffect, useRef, useState } from "react";

import {
  startMission,
} from "../ros/action/mission/mission";

import type {
  MissionFeedback,
  MissionGoal,
  MissionResult,
} from "../ros/action/mission/types";

export type MissionStatus =
  | "idle"
  | "running"
  | "succeeded"
  | "failed"
  | "cancelled";

export interface UseMissionReturn {
  status: MissionStatus;
  feedback: MissionFeedback | null;
  result: MissionResult | null;
  error: string | null;

  start: (
    goal: MissionGoal
  ) => void;

  cancel: () => void;

  reset: () => void;
}

export function useMission(
  namespace: string = ""
): UseMissionReturn {

  const [status, setStatus] =
    useState<MissionStatus>("idle");

  const [feedback, setFeedback] =
    useState<MissionFeedback | null>(
      null
    );

  const [result, setResult] =
    useState<MissionResult | null>(
      null
    );

  const [error, setError] =
    useState<string | null>(
      null
    );

  const cancelMissionRef =
    useRef<(() => void) | null>(
      null
    );

  const start = useCallback((goal: MissionGoal): void => {

      // Cancel any existing mission
      cancelMissionRef.current?.();

      setStatus("running");
      setFeedback(null);
      setResult(null);
      setError(null);

      const cancelMission =
        startMission(
          namespace,
          goal,
          {
            onFeedback: (feedback) => {
              setFeedback(feedback);
            },

            onResult: (result) => {
              setResult(result);
              setStatus(result.success? "succeeded" : "failed");
              cancelMissionRef.current = null;
            },

            onError: (error) => {
              setError(error.message);
              setStatus("failed");
              cancelMissionRef.current = null;
            },
          }
        );

      cancelMissionRef.current = cancelMission;
    }, [namespace]);

    const cancel = useCallback((): void => {

        if (cancelMissionRef.current === null) {
            return;
        }

        cancelMissionRef.current();
        cancelMissionRef.current = null;
        setStatus("cancelled");
    }, []);

    const reset = useCallback((): void => {

      cancelMissionRef.current?.();
      cancelMissionRef.current = null;

      setStatus("idle");
      setFeedback(null);
      setResult(null);
      setError(null);
    }, []);

  useEffect(() => {

    return () => {
      cancelMissionRef.current?.();
    };

  }, []);

  return {
    status,
    feedback,
    result,
    error,

    start,
    cancel,
    reset,
  };
}
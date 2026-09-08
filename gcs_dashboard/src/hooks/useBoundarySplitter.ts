import {
  useCallback,
  useState,
} from "react";

import {
  splitBoundary,
} from "../ros/service/boundarySplitter/boundarySplitter";

import type {
  BoundaryPoint,
  DroneBoundary,
} from "../ros/service/boundarySplitter/types";


export type BoundarySplitStatus =
  | "idle"
  | "splitting"
  | "succeeded"
  | "failed";


interface UseBoundarySplitterReturn {

  status: BoundarySplitStatus;

  droneBoundaries:
    DroneBoundary[] | null;

  error:
    string | null;

  split: (
    droneCount: number,
    boundary: BoundaryPoint[]
  ) => void;

  reset: () => void;
}


export function useBoundarySplitter():
  UseBoundarySplitterReturn {

  const [
    status,
    setStatus,
  ] = useState<BoundarySplitStatus>(
    "idle"
  );


  const [
    droneBoundaries,
    setDroneBoundaries,
  ] = useState<DroneBoundary[] | null>(
    null
  );


  const [
    error,
    setError,
  ] = useState<string | null>(
    null
  );


  const split = useCallback(
    (
      droneCount: number,
      boundary: BoundaryPoint[]
    ): void => {

      if (droneCount < 1) {
        setStatus("failed");

        setError(
          "Drone count must be at least 1."
        );

        return;
      }


      if (boundary.length < 3) {
        setStatus("failed");

        setError(
          "Boundary must contain at least 3 points."
        );

        return;
      }


      setStatus("splitting");

      setDroneBoundaries(null);

      setError(null);


      splitBoundary(
        {
          drone_count:
            droneCount,

          boundary,
        },

        {
          onResult: (result) => {

            if (!result.success) {

              setStatus("failed");

              setError(
                result.message ||
                "Boundary splitting failed."
              );

              return;
            }


            setDroneBoundaries(
              result.drone_boundaries
            );

            setStatus(
              "succeeded"
            );
          },


          onError: (error) => {

            setStatus("failed");

            setError(
              error.message
            );
          },
        }
      );

    },
    []
  );


  const reset = useCallback(
    (): void => {

      setStatus("idle");

      setDroneBoundaries(null);

      setError(null);

    },
    []
  );


  return {
    status,
    droneBoundaries,
    error,
    split,
    reset,
  };
}
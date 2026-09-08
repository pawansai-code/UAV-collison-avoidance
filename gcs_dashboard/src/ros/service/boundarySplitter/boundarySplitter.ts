import * as ROSLIB from "roslib";

import ros from "../../ros";

import type {
  BoundarySplitterRequest,
  BoundarySplitterResponse,
  BoundarySplitterCallbacks,
} from "./types";


const SERVICE_NAME = "/split_boundary";

const SERVICE_TYPE =
  "karna_interfaces/srv/SplitBoundary";


export function splitBoundary(
  request: BoundarySplitterRequest,
  callbacks: BoundarySplitterCallbacks = {}
): void {

  if (!ros.isConnected) {
    callbacks.onError?.(
      new Error(
        "ROS is not connected."
      )
    );

    return;
  }

  const service =
    new ROSLIB.Service({
      ros,

      name:
        SERVICE_NAME,

      serviceType:
        SERVICE_TYPE,
    });


  service.callService(
    request,
    (response: unknown) => {

      try {

        if (
          typeof response !== "object" ||
          response === null
        ) {
          throw new Error(
            "Invalid boundary splitter response."
          );
        }

        const result =
          response as BoundarySplitterResponse;

        callbacks.onResult?.(
          result
        );

      } catch (error) {

        callbacks.onError?.(
          error instanceof Error
            ? error
            : new Error(
                "Failed to process boundary splitter response."
              )
        );
      }
    },

    (error: string) => {

      callbacks.onError?.(
        new Error(error)
      );
    }
  );
}
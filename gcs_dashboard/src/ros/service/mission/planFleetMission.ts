import * as ROSLIB from "roslib";

import ros from "../../ros";
import type {
  GeoPoint,
  Drone,
  DroneMissionPlan,
  PlanFleetMissionRequest,
  PlanFleetMissionResponse,
} from "../../../types/mission";

const SERVICE_NAME = "/plan_fleet_mission";
const SERVICE_TYPE = "karna_interfaces/srv/PlanFleetMission";

/**
 * Call the single-roundtrip fleet planning service.
 * Takes the overall boundary and active drones, returns complete DroneMissionPlan[]
 * with partitions, survey waypoints, and non-crossing assignments.
 */
export function planFleetMission(
  boundary: GeoPoint[],
  drones: Drone[],
  fov: number = 0
): Promise<DroneMissionPlan[]> {
  return new Promise((resolve, reject) => {
    if (!ros.isConnected) {
      reject(new Error("ROS is not connected."));
      return;
    }

    const service = new ROSLIB.Service({
      ros,
      name: SERVICE_NAME,
      serviceType: SERVICE_TYPE,
    });

    const request: PlanFleetMissionRequest = {
      boundary,
      drones,
      fov,
    };

    const timer = setTimeout(() => {
      reject(new Error("Timeout waiting for /plan_fleet_mission response. Check if rosbridge write queue is saturated."));
    }, 15000);

    service.callService(
      request,
      (response: unknown) => {
        clearTimeout(timer);
        try {
          if (typeof response !== "object" || response === null) {
            reject(new Error("Invalid response from /plan_fleet_mission."));
            return;
          }

          const result = response as PlanFleetMissionResponse;
          if (!result.success) {
            reject(new Error(result.message || "Fleet planning failed."));
            return;
          }

          resolve(result.drone_plans);
        } catch (error) {
          reject(error instanceof Error ? error : new Error("Failed to process fleet planning response."));
        }
      },
      (error: string) => {
        clearTimeout(timer);
        reject(new Error(error));
      }
    );
  });
}

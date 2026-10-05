import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import { MissionStage } from "../types/stage";
import type {
  DroneMissionPlan,
  MissionFeedback,
  MissionResult,
  Drone,
} from "../types/mission";
import type { MissionBoundary } from "../helper/types";
import { isKmlFile } from "../helper/parser/kmlFile";
import { parseKmlBoundary } from "../helper/parser/kmlParser";
import { getBoundaryPoints } from "../helper/boundary/boundary";
import { planFleetMission } from "../ros/service/mission/planFleetMission";
import { startMission } from "../ros/action/mission/mission";
import { useFleetStore } from "./useFleetStore";
import { useSurvivorStore } from "./useSurvivorStore";

export type MissionExecutionStatus = "idle" | "running" | "succeeded" | "failed" | "aborted";

interface MissionStoreState {
  stage: MissionStage;
  droneCount: number;
  fov: number;

  // KML File & Boundary
  file: File | null;
  fileName: string | null;
  kmlRawText: string | null;
  boundary: MissionBoundary | null;
  loadingFile: boolean;
  fileError: string | null;

  // Single-roundtrip Fleet Planning
  planning: boolean;
  planError: string | null;
  dronePlans: Record<string, DroneMissionPlan>; // Keyed by namespace, e.g. "/karna_01"

  // Mission Execution
  missionStatus: MissionExecutionStatus;
  missionFeedback: MissionFeedback | null;
  missionResult: MissionResult | null;
  missionError: string | null;

  // Actions
  setStage: (stage: MissionStage) => void;
  setDroneCount: (count: number) => void;
  setFov: (fov: number) => void;
  loadKmlFile: (file: File) => Promise<void>;
  clearFile: () => void;
  planMission: () => Promise<void>;
  startMission: (missionId?: string) => void;
  abortMission: () => void;
  resetMission: () => void;
}

// Module-level cancel handler reference for currently executing mission
let cancelMissionRef: (() => void) | null = null;

export const useMissionStore = create<MissionStoreState>()(
  persist(
    (set, get) => ({
      stage: MissionStage.PREVIEW,
      droneCount: 2,
      fov: 100,

      file: null,
      fileName: null,
      kmlRawText: null,
      boundary: null,
      loadingFile: false,
      fileError: null,

      planning: false,
      planError: null,
      dronePlans: {},

      missionStatus: "idle",
      missionFeedback: null,
      missionResult: null,
      missionError: null,

      setStage: (stage) => set({ stage }),

      setDroneCount: (count) => {
        const safeCount = Math.max(1, Math.floor(count));
        set({ droneCount: safeCount });
        useFleetStore.getState().setDroneCount(safeCount);
      },

      setFov: (fov) => {
        const safeFov = Math.max(10, Math.min(170, fov));
        set({ fov: safeFov });
      },

      loadKmlFile: async (file) => {
        set({ loadingFile: true, fileError: null, planError: null });

        try {
          if (!isKmlFile(file)) {
            throw new Error("Please select a valid .kml file");
          }

          const kmlText = await file.text();
          const parsedBoundary = parseKmlBoundary(kmlText);

          // 1. Immediately show pre-load state on the map (overall boundary + drones + home base) while loading
          set({
            file,
            fileName: file.name,
            kmlRawText: kmlText,
            boundary: parsedBoundary,
            dronePlans: {},
            loadingFile: true,
          });

          // 2. Request fleet mission planning from ROS
          const boundaryPoints = getBoundaryPoints(parsedBoundary);
          const droneCount = useFleetStore.getState().droneCount || get().droneCount;
          const currentFov = get().fov;
          const fleetDrones = useFleetStore.getState().drones;
          const droneList: Drone[] = Object.values(fleetDrones)
            .slice(0, droneCount)
            .map((d) => ({
              id: d.info.id,
              current_location: d.telemetry?.current_location || {
                latitude: boundaryPoints[0]?.latitude || 13.0827,
                longitude: boundaryPoints[0]?.longitude || 80.2707,
                altitude: 0.0,
              },
              base_location: d.telemetry?.home_location || {
                latitude: boundaryPoints[0]?.latitude || 13.0827,
                longitude: boundaryPoints[0]?.longitude || 80.2707,
                altitude: 0.0,
              },
            }));

          const plans = await planFleetMission(boundaryPoints, droneList, currentFov);

          const plansByNamespace: Record<string, DroneMissionPlan> = {};
          for (const plan of plans) {
            plansByNamespace[plan.drone_namespace] = plan;
          }

          set({
            dronePlans: plansByNamespace,
            loadingFile: false,
            fileError: null,
            planError: null,
          });
        } catch (error) {
          // If ROS is disconnected or planning fails, do not keep boundary and show warning to try again
          const msg =
            error instanceof Error && error.message.includes("valid .kml")
              ? error.message
              : "Fleet planning failed: ROS is not connected or service unavailable. Please ensure ROS is running and try uploading again.";

          set({
            file: null,
            fileName: null,
            kmlRawText: null,
            boundary: null,
            dronePlans: {},
            loadingFile: false,
            fileError: msg,
          });
        }
      },

      clearFile: () => {
        set({
          file: null,
          fileName: null,
          kmlRawText: null,
          boundary: null,
          fileError: null,
          planError: null,
          missionError: null,
          dronePlans: {},
        });
      },

      planMission: async () => {
        const { boundary, droneCount } = get();

        if (!boundary) {
          set({ planError: "No mission boundary loaded." });
          return;
        }

        set({ planning: true, planError: null });

        try {
          const boundaryPoints = getBoundaryPoints(boundary);

          // Collect active drones from useFleetStore
          const fleetDrones = useFleetStore.getState().drones;
          const droneList: Drone[] = Object.values(fleetDrones)
            .slice(0, droneCount)
            .map((d) => ({
              id: d.info.id,
              current_location: d.telemetry?.current_location || {
                latitude: 13.0827,
                longitude: 80.2707,
                altitude: 0.0,
              },
              base_location: d.telemetry?.home_location || {
                latitude: 13.0827,
                longitude: 80.2707,
                altitude: 0.0,
              },
            }));

          // Call single-roundtrip planning service
          const currentFov = get().fov;
          const plans = await planFleetMission(boundaryPoints, droneList, currentFov);

          const plansByNamespace: Record<string, DroneMissionPlan> = {};
          for (const plan of plans) {
            plansByNamespace[plan.drone_namespace] = plan;
          }

          set({
            dronePlans: plansByNamespace,
            planning: false,
          });
        } catch (error) {
          set({
            planning: false,
            planError: error instanceof Error ? error.message : "Failed to plan fleet mission",
          });
        }
      },

      startMission: (missionId) => {
        const { dronePlans, missionStatus } = get();

        if (missionStatus === "running") {
          return;
        }

        const plansArray = Object.values(dronePlans);
        if (plansArray.length === 0) {
          set({ missionError: "No mission plans available to start." });
          return;
        }

        // Cancel any previous active mission handle
        if (cancelMissionRef) {
          cancelMissionRef();
          cancelMissionRef = null;
        }

        const id = missionId || `NIDAR-${new Date().getFullYear()}-${String(Date.now()).slice(-4)}`;

        set({
          missionStatus: "running",
          stage: MissionStage.SURVEY,
          missionFeedback: null,
          missionResult: null,
          missionError: null,
        });

        cancelMissionRef = startMission(
          "",
          {
            mission_id: id,
            drone_plans: plansArray,
          },
          {
            onFeedback: (feedback) => {
              set((state) => {
                // Auto-advance stage if indicated by feedback
                let nextStage = state.stage;
                if (feedback.current_stage === 2 && state.stage < MissionStage.DELIVERY) {
                  nextStage = MissionStage.DELIVERY;
                } else if (feedback.current_stage === 3 && state.stage < MissionStage.REPORT) {
                  nextStage = MissionStage.REPORT;
                }
                return {
                  missionFeedback: feedback,
                  stage: nextStage,
                };
              });
            },

            onResult: (result) => {
              cancelMissionRef = null;
              set({
                missionResult: result,
                missionStatus: result.success ? "succeeded" : "failed",
                stage: MissionStage.REPORT,
              });
            },

            onError: (error) => {
              cancelMissionRef = null;
              set({
                missionError: error.message,
                missionStatus: "failed",
              });
            },
          }
        );
      },

      abortMission: () => {
        if (cancelMissionRef) {
          cancelMissionRef();
          cancelMissionRef = null;
        }
        set({
          missionStatus: "aborted",
          stage: MissionStage.REPORT,
        });
      },

      resetMission: () => {
        if (cancelMissionRef) {
          cancelMissionRef();
          cancelMissionRef = null;
        }

        // 1. Wipe out all localStorage data
        try {
          if (typeof window !== "undefined" && window.localStorage) {
            window.localStorage.clear();
          }
        } catch (err) {
          console.error("Failed to clear localStorage:", err);
        }

        // 2. Reset mission store state
        set({
          stage: MissionStage.PREVIEW,
          file: null,
          fileName: null,
          kmlRawText: null,
          boundary: null,
          loadingFile: false,
          fileError: null,
          planning: false,
          planError: null,
          dronePlans: {},
          missionStatus: "idle",
          missionFeedback: null,
          missionResult: null,
          missionError: null,
        });

        // 3. Reset survivor data (clears survivors list & selection while keeping ROS topic subscription alive)
        useSurvivorStore.getState().resetSurvivors();

        // 4. Clear telemetry, detection, and last seen data for all drones while keeping ROS topic subscriptions alive
        useFleetStore.getState().clearAllTelemetry();
      },
    }),
    {
      name: "nidar_mission_store",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        stage: state.stage,
        droneCount: state.droneCount,
        fov: state.fov,
        boundary: state.boundary,
        dronePlans: state.dronePlans,
        missionStatus: state.missionStatus,
        missionFeedback: state.missionFeedback,
        missionResult: state.missionResult,
        missionError: state.missionError,
        planError: state.planError,
        fileName: state.fileName,
        kmlRawText: state.kmlRawText,
      }),
      onRehydrateStorage: () => (state) => {
        if (!state) return;
        if (state.fileName && state.kmlRawText) {
          try {
            state.file = new File([state.kmlRawText], state.fileName, {
              type: "application/vnd.google-earth.kml+xml",
            });
          } catch {
            state.file = {
              name: state.fileName,
              text: async () => state.kmlRawText ?? "",
              size: state.kmlRawText.length,
              type: "application/vnd.google-earth.kml+xml",
            } as unknown as File;
          }
        }
      },
    }
  )
);

// Automatically keep useMissionStore.droneCount in sync with useFleetStore.droneCount
useFleetStore.subscribe((state) => {
  const currentCount = state.droneCount;
  if (useMissionStore.getState().droneCount !== currentCount) {
    useMissionStore.setState({ droneCount: currentCount });
  }
});


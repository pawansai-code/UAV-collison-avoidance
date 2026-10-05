import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import type { DroneTelemetry } from "../types/telemetry";
import type { Detection } from "../types/detection";
import { subscribeDroneTelemetry } from "../ros/topic/telemetry";
import { subscribeDetections } from "../ros/topic/detections";

export interface DroneInfo {
  id: string;
  namespace: string;
  name: string;
}

export interface DroneState {
  info: DroneInfo;
  telemetry: DroneTelemetry | null;
  detections: Detection[];
  lastSeen: number | null;
  isSubscribed: boolean;
}

interface FleetStoreState {
  drones: Record<string, DroneState>; // Keyed by namespace, e.g. "/karna_01"
  droneCount: number;
  activeNamespace: string | null;

  // Actions
  setDroneCount: (count: number) => void;
  increaseDroneCount: () => void;
  decreaseDroneCount: () => void;
  addDrone: (customInfo?: Partial<DroneInfo>) => DroneInfo;
  removeDrone: (namespace?: string) => void;
  registerDrone: (info: DroneInfo) => void;
  unregisterDrone: (namespace: string) => void;
  updateTelemetry: (namespace: string, telemetry: DroneTelemetry) => void;
  updateDetections: (namespace: string, detections: Detection[]) => void;
  clearTelemetry: (namespace: string) => void;
  clearAllTelemetry: () => void;
  setActiveDrone: (namespace: string | null) => void;
  subscribeDrone: (namespace: string) => () => void;
}

/**
 * Creates a DroneInfo object with consistent naming and namespace conventions.
 * E.g., index 1 -> id: "karna_01", namespace: "/karna_01", name: "Karna 01"
 */
export const createDroneInfo = (
  index: number,
  customName?: string
): DroneInfo => {
  const pad = String(index).padStart(2, "0");
  return {
    id: `karna_${pad}`,
    namespace: `/karna_${pad}`,
    name: customName || `Karna ${pad}`,
  };
};

/**
 * Resolves the next numerical drone index based on current drone IDs.
 */
export const getNextDroneIndex = (drones: Record<string, DroneState>): number => {
  const indices = Object.values(drones).map((d) => {
    const match = d.info.id.match(/\d+$/);
    return match ? parseInt(match[0], 10) : 0;
  });
  const maxIndex = indices.length > 0 ? Math.max(...indices) : 0;
  return maxIndex + 1;
};

export const createInitialDroneState = (info: DroneInfo): DroneState => ({
  info,
  telemetry: null,
  detections: [],
  lastSeen: null,
  isSubscribed: false,
});

export const DEFAULT_INITIAL_DRONE_COUNT = 2;

// Initial configured drones
export const INITIAL_DRONES: DroneInfo[] = [
  createDroneInfo(1),
  createDroneInfo(2),
];

// Active subscriptions cleanup map (namespace -> cleanup function)
const activeSubscribers = new Map<string, () => void>();

export const useFleetStore = create<FleetStoreState>()(
  persist(
    (set, get) => {
      const initialDronesState: Record<string, DroneState> = {};
  for (const info of INITIAL_DRONES) {
    initialDronesState[info.namespace] = createInitialDroneState(info);
  }

  return {
    drones: initialDronesState,
    droneCount: INITIAL_DRONES.length,
    activeNamespace: INITIAL_DRONES[0]?.namespace ?? null,

    setDroneCount: (count: number) => {
      const targetCount = Math.max(1, Math.floor(count));
      const currentDrones = get().drones;
      const currentEntries = Object.entries(currentDrones);
      const currentCount = currentEntries.length;

      if (targetCount === currentCount) {
        return;
      }

      if (targetCount > currentCount) {
        // Automatically add new drones up to targetCount
        const newDrones = { ...currentDrones };
        for (let i = currentCount + 1; i <= targetCount; i++) {
          let candidateIndex = i;
          let info = createDroneInfo(candidateIndex);
          while (newDrones[info.namespace]) {
            candidateIndex++;
            info = createDroneInfo(candidateIndex);
          }
          newDrones[info.namespace] = createInitialDroneState(info);
        }

        const remainingKeys = Object.keys(newDrones);
        set((state) => ({
          drones: newDrones,
          droneCount: remainingKeys.length,
          activeNamespace: state.activeNamespace || remainingKeys[0] || null,
        }));
      } else {
        // Automatically decrease drones: remove excess drones from the tail
        const excessCount = currentCount - targetCount;
        const toRemove = currentEntries.slice(-excessCount).map(([ns]) => ns);

        // Clean up subscriptions for removed drones
        for (const ns of toRemove) {
          const cleanup = activeSubscribers.get(ns);
          if (cleanup) {
            cleanup();
            activeSubscribers.delete(ns);
          }
        }

        set((state) => {
          const nextDrones = { ...state.drones };
          for (const ns of toRemove) {
            delete nextDrones[ns];
          }
          const remainingKeys = Object.keys(nextDrones);
          return {
            drones: nextDrones,
            droneCount: remainingKeys.length,
            activeNamespace: toRemove.includes(state.activeNamespace || "")
              ? (remainingKeys[0] ?? null)
              : state.activeNamespace,
          };
        });
      }
    },

    increaseDroneCount: () => {
      const currentCount = Object.keys(get().drones).length;
      get().setDroneCount(currentCount + 1);
    },

    decreaseDroneCount: () => {
      const currentCount = Object.keys(get().drones).length;
      if (currentCount > 1) {
        get().setDroneCount(currentCount - 1);
      }
    },

    addDrone: (customInfo) => {
      const currentDrones = get().drones;
      const nextIndex = getNextDroneIndex(currentDrones);
      const defaultInfo = createDroneInfo(nextIndex);
      const info: DroneInfo = {
        ...defaultInfo,
        ...customInfo,
      };

      set((state) => {
        if (state.drones[info.namespace]) return state;
        const nextDrones = {
          ...state.drones,
          [info.namespace]: createInitialDroneState(info),
        };
        const remainingKeys = Object.keys(nextDrones);
        return {
          drones: nextDrones,
          droneCount: remainingKeys.length,
          activeNamespace: state.activeNamespace || info.namespace,
        };
      });

      return info;
    },

    removeDrone: (namespace) => {
      const currentDrones = get().drones;
      const entries = Object.entries(currentDrones);
      if (entries.length <= 1) {
        return; // Maintain minimum 1 drone
      }

      const targetNs = namespace || entries[entries.length - 1][0];
      get().unregisterDrone(targetNs);
    },

    registerDrone: (info) => {
      set((state) => {
        if (state.drones[info.namespace]) return state;
        const nextDrones = {
          ...state.drones,
          [info.namespace]: createInitialDroneState(info),
        };
        const remainingKeys = Object.keys(nextDrones);
        return {
          drones: nextDrones,
          droneCount: remainingKeys.length,
          activeNamespace: state.activeNamespace || info.namespace,
        };
      });
    },

    unregisterDrone: (namespace) => {
      // Clean up active subscriptions if any
      const cleanup = activeSubscribers.get(namespace);
      if (cleanup) {
        cleanup();
        activeSubscribers.delete(namespace);
      }

      set((state) => {
        if (!state.drones[namespace]) return state;
        const nextDrones = { ...state.drones };
        delete nextDrones[namespace];
        const remainingKeys = Object.keys(nextDrones);
        return {
          drones: nextDrones,
          droneCount: remainingKeys.length,
          activeNamespace: state.activeNamespace === namespace
            ? (remainingKeys[0] ?? null)
            : state.activeNamespace,
        };
      });
    },

    updateTelemetry: (namespace, telemetry) => {
      set((state) => {
        const drone = state.drones[namespace];
        if (!drone) return state;

        return {
          drones: {
            ...state.drones,
            [namespace]: {
              ...drone,
              telemetry,
              lastSeen: Date.now(),
            },
          },
        };
      });
    },

    updateDetections: (namespace, detections) => {
      set((state) => {
        const drone = state.drones[namespace];
        if (!drone) return state;

        return {
          drones: {
            ...state.drones,
            [namespace]: {
              ...drone,
              detections,
            },
          },
        };
      });
    },

    clearTelemetry: (namespace) => {
      set((state) => {
        const drone = state.drones[namespace];
        if (!drone) return state;

        return {
          drones: {
            ...state.drones,
            [namespace]: {
              ...drone,
              telemetry: null,
              detections: [],
              lastSeen: null,
            },
          },
        };
      });
    },

    clearAllTelemetry: () => {
      set((state) => {
        const nextDrones = { ...state.drones };
        for (const [ns, drone] of Object.entries(nextDrones)) {
          nextDrones[ns] = {
            ...drone,
            telemetry: null,
            detections: [],
            lastSeen: null,
          };
        }
        return {
          drones: nextDrones,
        };
      });
    },

    setActiveDrone: (namespace) => set({ activeNamespace: namespace }),

    subscribeDrone: (namespace) => {
      // Re-use active subscription if already active
      if (activeSubscribers.has(namespace)) {
        return () => {};
      }

      // 1. Subscribe to native DroneTelemetry
      const unsubNative = subscribeDroneTelemetry(namespace, (telemetry) => {
        get().updateTelemetry(namespace, telemetry);
      });

      // 2. Subscribe to camera ML detections
      const unsubDetections = subscribeDetections(namespace, (detectionArray) => {
        get().updateDetections(namespace, detectionArray.detections || []);
      });

      const cleanup = () => {
        unsubNative();
        unsubDetections();
        activeSubscribers.delete(namespace);
        set((state) => {
          const drone = state.drones[namespace];
          if (!drone) return state;
          return {
            drones: {
              ...state.drones,
              [namespace]: {
                ...drone,
                isSubscribed: false,
              },
            },
          };
        });
      };

      activeSubscribers.set(namespace, cleanup);

      set((state) => {
        const drone = state.drones[namespace];
        if (!drone) return state;
        return {
          drones: {
            ...state.drones,
            [namespace]: {
              ...drone,
              isSubscribed: true,
            },
          },
        };
      });

      return cleanup;
    },
  };
  },
  {
    name: "nidar_fleet_store",
    storage: createJSONStorage(() => localStorage),
    partialize: (state) => ({
      droneCount: state.droneCount,
      activeNamespace: state.activeNamespace,
      drones: state.drones,
    }),
    onRehydrateStorage: () => (state) => {
      if (!state) return;
      const cleaned: Record<string, DroneState> = {};
      for (const [ns, drone] of Object.entries(state.drones || {})) {
        cleaned[ns] = {
          ...drone,
          isSubscribed: false,
        };
      }
      state.drones = cleaned;
    },
  }
)
);


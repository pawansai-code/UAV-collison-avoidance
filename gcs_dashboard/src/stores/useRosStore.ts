import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import ros from "../ros/ros";

export type RosConnectionStatus = "disconnected" | "connecting" | "connected" | "error";

export const DEFAULT_RECONNECT_INTERVAL_MS = 3000;

interface RosState {
  status: RosConnectionStatus;
  url: string;
  error: string | null;
  autoReconnect: boolean;
  reconnectInterval: number; // in milliseconds

  // Actions
  setStatus: (status: RosConnectionStatus) => void;
  setError: (error: string | null) => void;
  setUrl: (url: string) => void;
  setAutoReconnect: (autoReconnect: boolean) => void;
  setReconnectInterval: (interval: number) => void;
  connect: (url?: string) => void;
  disconnect: () => void;
}

let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
let isManualDisconnect = false;

export const useRosStore = create<RosState>()(
  persist(
    (set, get) => {
      // Synchronize initial status with the ros singleton
      const initialStatus: RosConnectionStatus = ros.isConnected ? "connected" : "disconnected";

      const clearReconnectTimer = () => {
        if (reconnectTimer !== null) {
          clearTimeout(reconnectTimer);
          reconnectTimer = null;
        }
      };

      const scheduleReconnect = () => {
        clearReconnectTimer();

        const state = get?.();
        const autoReconnect = state ? state.autoReconnect : true;
        const status = state ? state.status : initialStatus;
        const interval = (state && state.reconnectInterval) || DEFAULT_RECONNECT_INTERVAL_MS;

        if (!autoReconnect || isManualDisconnect) {
          return;
        }

        // Avoid scheduling if already connected or currently connecting
        if (ros.isConnected || status === "connected" || status === "connecting") {
          return;
        }

        reconnectTimer = setTimeout(() => {
          reconnectTimer = null;
          const currentState = get?.();
          const currentAutoReconnect = currentState ? currentState.autoReconnect : true;
          const currentStatus = currentState ? currentState.status : "disconnected";

          if (!currentAutoReconnect || isManualDisconnect) {
            return;
          }

          if (!ros.isConnected && currentStatus !== "connected" && currentStatus !== "connecting") {
            if (currentState && typeof currentState.connect === "function") {
              currentState.connect();
            } else {
              useRosStore.getState().connect();
            }
          }
        }, interval);
      };

      ros.on("connection", () => {
        clearReconnectTimer();
        isManualDisconnect = false;
        set({ status: "connected", error: null });
      });

      ros.on("close", () => {
        set({ status: "disconnected" });
        scheduleReconnect();
      });

      ros.on("error", (error: unknown) => {
        const errorMsg = error instanceof Error ? error.message : "ROS connection error";
        set({ status: "error", error: errorMsg });
        scheduleReconnect();
      });

      return {
        status: initialStatus,
        url: "ws://localhost:9090",
        error: null,
        autoReconnect: true,
        reconnectInterval: DEFAULT_RECONNECT_INTERVAL_MS,

        setStatus: (status) => {
          set({ status });
          if (status === "disconnected" || status === "error") {
            scheduleReconnect();
          } else if (status === "connected") {
            clearReconnectTimer();
          }
        },

        setError: (error) => set({ error }),

        setUrl: (url) => set({ url }),

        setAutoReconnect: (autoReconnect) => {
          if (autoReconnect) {
            isManualDisconnect = false;
          }
          set({ autoReconnect });
          if (!autoReconnect) {
            clearReconnectTimer();
          } else if (!ros.isConnected && (get()?.status === "disconnected" || get()?.status === "error")) {
            scheduleReconnect();
          }
        },

        setReconnectInterval: (interval) => {
          set({ reconnectInterval: interval });
          if (reconnectTimer !== null) {
            scheduleReconnect();
          }
        },

        connect: (newUrl) => {
          clearReconnectTimer();
          isManualDisconnect = false;

          const urlToUse = newUrl || get()?.url || "ws://localhost:9090";
          set({ status: "connecting", error: null, url: urlToUse });

          try {
            const result = ros.connect(urlToUse);
            if (result && typeof (result as Promise<void>).catch === "function") {
              (result as Promise<void>).catch((err: unknown) => {
                const errorMsg = err instanceof Error ? err.message : "Failed to connect to ROS";
                if (get()?.status !== "connected") {
                  set({
                    status: "error",
                    error: errorMsg,
                  });
                  scheduleReconnect();
                }
              });
            }
          } catch (err) {
            set({
              status: "error",
              error: err instanceof Error ? err.message : "Failed to connect to ROS",
            });
            scheduleReconnect();
          }
        },

        disconnect: () => {
          isManualDisconnect = true;
          clearReconnectTimer();
          try {
            ros.close();
          } finally {
            set({ status: "disconnected" });
          }
        },
      };
    },
    {
      name: "nidar_ros_store",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        url: state.url,
        status: state.status,
        error: state.error,
        autoReconnect: state.autoReconnect,
        reconnectInterval: state.reconnectInterval,
      }),
      onRehydrateStorage: () => (state) => {
        if (state) {
          // If stored status was marked connected but ros socket is actually not connected,
          // update to disconnected and initiate auto-reconnect if enabled
          if (!ros.isConnected && state.status === "connected") {
            state.setStatus("disconnected");
          }
        }
      },
    }
  )
);

// If initially not connected, schedule reconnect after initial store setup
if (!ros.isConnected) {
  setTimeout(() => {
    const state = useRosStore.getState();
    if (!ros.isConnected && state.status !== "connected" && state.status !== "connecting") {
      state.setStatus("disconnected");
    }
  }, 0);
}

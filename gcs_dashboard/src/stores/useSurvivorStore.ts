import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import type { Survivor } from "../types/survivor";
import { subscribeSurvivors } from "../ros/topic/survivors";

interface SurvivorStoreState {
  survivors: Survivor[];
  viewMode: "map" | "survivor";
  filterStatus: "all" | "detected" | "delivery_scheduled" | "delivered";
  selectedSurvivorId: string | null;
  isSubscribed: boolean;

  // Actions
  setSurvivors: (survivors: Survivor[]) => void;
  setViewMode: (mode: "map" | "survivor") => void;
  setFilterStatus: (status: "all" | "detected" | "delivery_scheduled" | "delivered") => void;
  setSelectedSurvivor: (id: string | null) => void;
  subscribeToSurvivors: () => () => void;
  resetSurvivors: () => void;
}

let activeSurvivorSubCleanup: (() => void) | null = null;

export const useSurvivorStore = create<SurvivorStoreState>()(
  persist(
    (set) => ({
      survivors: [],
      viewMode: "map",
      filterStatus: "all",
      selectedSurvivorId: null,
      isSubscribed: false,

      setSurvivors: (survivors) => set({ survivors }),

      setViewMode: (viewMode) => set({ viewMode }),

      setFilterStatus: (filterStatus) => set({ filterStatus }),

      setSelectedSurvivor: (selectedSurvivorId) => set({ selectedSurvivorId }),

      resetSurvivors: () =>
        set({
          survivors: [],
          selectedSurvivorId: null,
          filterStatus: "all",
          viewMode: "map",
        }),

      subscribeToSurvivors: () => {
        if (activeSurvivorSubCleanup) {
          return activeSurvivorSubCleanup;
        }

        const unsub = subscribeSurvivors((list) => {
          set({ survivors: list.survivors || [] });
        });

        activeSurvivorSubCleanup = () => {
          unsub();
          activeSurvivorSubCleanup = null;
          set({ isSubscribed: false });
        };

        set({ isSubscribed: true });
        return activeSurvivorSubCleanup;
      },
    }),
    {
      name: "nidar_survivor_store",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        survivors: state.survivors,
        viewMode: state.viewMode,
        filterStatus: state.filterStatus,
        selectedSurvivorId: state.selectedSurvivorId,
      }),
      onRehydrateStorage: () => (state) => {
        if (state) {
          state.isSubscribed = false;
        }
      },
    }
  )
);


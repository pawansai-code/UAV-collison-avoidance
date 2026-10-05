import { useEffect } from "react";
import { useFleetStore } from "../stores/useFleetStore";
import { useRosStore } from "../stores/useRosStore";
import type { DroneTelemetry } from "../types/telemetry";

interface TelemetryState {
  data: DroneTelemetry | null;
  connected: boolean;
}

export function useTelemetry(namespace: string): TelemetryState {
  const connected = useRosStore((s) => s.status === "connected");
  const data = useFleetStore((s) => s.drones[namespace]?.telemetry ?? null);
  const subscribeDrone = useFleetStore((s) => s.subscribeDrone);

  useEffect(() => {
    const unsub = subscribeDrone(namespace);
    return () => {
      unsub();
    };
  }, [namespace, subscribeDrone]);

  return {
    data,
    connected,
  };
}
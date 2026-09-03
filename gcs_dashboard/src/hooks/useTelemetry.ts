import { useEffect, useState } from "react";

import ros from "../ros/ros";
import { subscribeTelemetry } from "../ros/topics/telemetry";
import type { Telemetry } from "../types/telemetry";

interface TelemetryState {
  data: Telemetry | null;
  connected: boolean;
}

export function useTelemetry(
  namespace: string
): TelemetryState {

  const [data, setData] = useState<Telemetry | null>(null);
  const [connected, setConnected] = useState(false);

  useEffect(() => {

    const handleConnection = () => {
      setConnected(true);
    };

    const handleClose = () => {
      setConnected(false);
    };

    ros.on("connection", handleConnection);
    ros.on("close", handleClose);

    setConnected(ros.isConnected);
    setData(null);

    const unsubscribe = subscribeTelemetry(
      namespace,
      (telemetry) => {
        setData(telemetry);
      }
    );

    return () => {
      ros.off("connection", handleConnection);
      ros.off("close", handleClose);
      unsubscribe();
    };

  }, [namespace]);

  return {
    data,
    connected,
  };
}
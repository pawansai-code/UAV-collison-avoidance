import { useEffect, useState } from "react";

import ros from "../ros/ros";
import { subscribeTelemetry } from "../ros/telemetry";
import type { Telemetry } from "../types/telemetry";

interface TelemetryState {
  data: Telemetry | null;
  connected: boolean;
}

export function useTelemetry(): TelemetryState {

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

    const unsubscribe = subscribeTelemetry((telemetry) => {
      setData(telemetry);
    });

    return () => {
      ros.off("connection", handleConnection);
      ros.off("close", handleClose);
      unsubscribe();
    };

  }, []);

  return {
    data,
    connected,
  };
}
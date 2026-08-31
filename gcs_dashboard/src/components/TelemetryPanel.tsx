// import { useEffect } from "react";
import { useTelemetry } from "../hooks/useTelemetry";

export default function TelemetryPanel() {

  const { data, connected } = useTelemetry();
  // console.log("TelemetryPanel data:", data, "connected:", connected);

  // useEffect(() => {
  //   if (data) {
  //     console.log("TelemetryPanel data updated:", data);
  //   }
  // }, [data]);

  if (!connected) {
    return <div>Waiting for ROS connection...</div>;
  }

  if (!data) {
    return <div>Connected to ROS. Waiting for telemetry...</div>;
  }

  return (
    <div>
      <h2>Telemetry</h2>

      <p>
        Latitude: {data.gps.latitude}
      </p>

      <p>
        Longitude: {data.gps.longitude}
      </p>

      <p>
        Altitude: {data.gps.altitude} m
      </p>

      <p>
        Battery: {data.battery.remaining}%
      </p>

      <p>
        Voltage: {data.battery.voltage} V
      </p>

      <p>
        Mode: {data.flight.mode}
      </p>

      <p>
        Armed: {data.flight.armed ? "YES" : "NO"}
      </p>
    </div>
  );
}
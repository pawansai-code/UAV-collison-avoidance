import { useState } from "react";
import { sendCommand } from "../../ros/topic/command";
import { startReturnToHome } from "../../ros/action/returnToHome";
import type { ReturnToHomeFeedback } from "../../ros/action/returnToHome";

interface FlightControlsProps {
  namespace: string;
}

export default function FlightControls({
  namespace,
}: FlightControlsProps) {
  const [rthStatus, setRthStatus] = useState<string | null>(null);
  const [cancelRth, setCancelRth] = useState<(() => void) | null>(null);

  const handleReturnToHomeAction = (): void => {
    setRthStatus("Initiating Return to Home...");
    const cancel = startReturnToHome(
      namespace,
      { return_altitude: 15, land_on_arrival: true },
      {
        onFeedback: (feedback: ReturnToHomeFeedback) => {
          setRthStatus(
            `${feedback.current_status} - Dist: ${feedback.distance_to_home.toFixed(1)}m, Alt: ${feedback.current_altitude.toFixed(1)}m (${feedback.progress_percentage.toFixed(0)}%)`
          );
        },
        onResult: (result) => {
          setRthStatus(result.success ? "RTH Succeeded" : `RTH Failed: ${result.message}`);
          setCancelRth(null);
        },
        onError: (err) => {
          setRthStatus(`RTH Error: ${err.message}`);
          setCancelRth(null);
        },
      }
    );
    setCancelRth(() => cancel);
  };

  const handleCancelRth = (): void => {
    if (cancelRth) {
      cancelRth();
      setCancelRth(null);
      setRthStatus("RTH Cancelled");
    }
  };

  return (
    <div style={{ margin: "10px 0" }}>
      <button onClick={() => sendCommand(namespace, "ARM")}>ARM</button>
      <button onClick={() => sendCommand(namespace, "DISARM")}>DISARM</button>
      <button onClick={() => sendCommand(namespace, "TAKEOFF", { altitude: 10 })}>
        TAKEOFF
      </button>
      <button onClick={() => sendCommand(namespace, "LAND")}>LAND</button>
      <button onClick={() => sendCommand(namespace, "RTL")}>RTL</button>
      <button
        onClick={() =>
          sendCommand(namespace, "GOTO", {
            latitude: 13.0827,
            longitude: 80.2707,
            altitude: 100,
          })
        }
      >
        GOTO
      </button>

      <button
        onClick={cancelRth ? handleCancelRth : handleReturnToHomeAction}
        style={{
          marginLeft: "8px",
          backgroundColor: cancelRth ? "#ff4d4f" : "#1890ff",
          color: "white",
          cursor: "pointer",
        }}
      >
        {cancelRth ? "Cancel RTH Action" : "Return To Home (Action)"}
      </button>

      {rthStatus && (
        <span style={{ marginLeft: "8px", fontSize: "0.85em", color: "#666" }}>
          {rthStatus}
        </span>
      )}
    </div>
  );
}
import { sendCommand } from "../ros/topics/command";

interface FlightControlsProps {
  namespace: string;
}

export default function FlightControls({
  namespace,
}: FlightControlsProps) {

  return (
    <div>

      <button
        onClick={() =>
          sendCommand(namespace, "ARM")
        }
      >
        ARM
      </button>

      <button
        onClick={() =>
          sendCommand(namespace, "DISARM")
        }
      >
        DISARM
      </button>

      <button
        onClick={() =>
          sendCommand(namespace, "TAKEOFF", {
            altitude: 10,
          })
        }
      >
        TAKEOFF
      </button>

      <button
        onClick={() =>
          sendCommand(namespace, "LAND")
        }
      >
        LAND
      </button>

      <button
        onClick={() =>
          sendCommand(namespace, "RTL")
        }
      >
        RTL
      </button>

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

    </div>
  );
}
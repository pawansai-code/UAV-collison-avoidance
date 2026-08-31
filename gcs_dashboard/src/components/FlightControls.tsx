import { sendCommand } from "../ros/commands";

export default function FlightControls() {
  return (
    <div>
      <button onClick={() => sendCommand("ARM")}>
        ARM
      </button>

      <button onClick={() => sendCommand("DISARM")}>
        DISARM
      </button>

      <button
        onClick={() =>
          sendCommand("TAKEOFF", {
            altitude: 10,
          })
        }
      >
        TAKEOFF
      </button>

      <button onClick={() => sendCommand("LAND")}>
        LAND
      </button>

      <button onClick={() => sendCommand("RTL")}>
        RTL
      </button>

      <button onClick={() => sendCommand("GOTO", {
            latitude: 13.0827,
            longitude: 80.2707,
            altitude: 100,
        })}>
        GOTO
      </button>
    </div>
  );
}
import CameraFeed from "./components/CameraFeed";
import FlightControls from "./components/FlightControls";
import TelemetryPanel from "./components/TelemetryPanel";

function App() {
  return (
    <>
      <TelemetryPanel />
      <FlightControls />
      <CameraFeed />
    </>
  )
}

export default App

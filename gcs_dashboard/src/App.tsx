import CameraFeed from "./components/CameraFeed";
import FlightControls from "./components/FlightControls";
import MissionUploader from "./components/MissionUploader";
import TelemetryPanel from "./components/TelemetryPanel";

interface Drone {
  id: string;
  namespace: string;
  name: string;
}

// const DRONES: Drone[] = [
//   {
//     id: "karna",
//     namespace: "",
//     name: "Karna",
//   },
// ];

const DRONES: Drone[] = [
  {
    id: "karna_01",
    namespace: "/karna_01",
    name: "Karna 01",
  },
  {
    id: "karna_02",
    namespace: "/karna_02",
    name: "Karna 02",
  },
];

function App() {

  return (
    <>
      <MissionUploader
        droneCount={
          DRONES.length
        }
      />
      
      {DRONES.map((drone) => (
        <section key={drone.id}>

          <h1>{drone.name}</h1>

          <TelemetryPanel
            namespace={drone.namespace}
          />

          <FlightControls
            namespace={drone.namespace}
          />

          <CameraFeed
            namespace={drone.namespace}
          />

        </section>
      ))}
    </>
  );
}

export default App;
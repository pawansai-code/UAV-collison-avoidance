import { useFleetStore } from "../stores/useFleetStore";
import SectionHeader from "./ui/SectionHeader";
import DroneCard from "./drone/DroneCard";

export default function DroneDetails() {
  const drones = useFleetStore((s) => s.drones);
  const droneList = Object.values(drones);

  return (
    <section className="shrink-0 p-4">
      <SectionHeader title="DRONE DETAILS" />

      {droneList.length > 0 ? (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 pb-4">
          {droneList.map((drone, index) => (
            <DroneCard
              key={drone.info.namespace}
              namespace={drone.info.namespace}
              name={drone.info.name}
              id={drone.info.id}
              index={index}
            />
          ))}
        </div>
      ) : (
        <div className="p-8 text-center bg-white border border-slate-200 rounded-2xl text-slate-400">
          No drones currently configured in fleet.
        </div>
      )}
    </section>
  );
}

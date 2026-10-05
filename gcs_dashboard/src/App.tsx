import DroneDetails from "./components/DroneDetails";
import MapDetails from "./components/MapDetails";
import MissionDetails from "./components/MissionDetails";

function App() {
  return (
    <main className="flex flex-row h-svh overflow-hidden bg-slate-50">
      {/* Left Panel: Header + Scrollable Content */}
      <div className="flex flex-col w-[50vw] h-svh border-r border-slate-200">
        {/* Header - Fixed to top of left panel */}
        <header className="shrink-0 h-14 bg-white/95 backdrop-blur-xs border-b border-slate-200 px-6 flex items-center justify-between shadow-2xs z-10">
          <div className="flex items-center gap-3">
            <img
              src="/nidar-logo.png"
              alt="NIDAR"
              className="h-7 w-auto object-contain select-none"
            />
            <div className="h-5 w-[1.5px] bg-slate-300" />
            <span className="text-sm font-semibold text-slate-500 tracking-tight select-none">
              Edition 2
            </span>
            <div className="h-5 w-[1.5px] bg-slate-300" />
            <span className="text-sm font-semibold text-slate-500 tracking-tight select-none">
              Rudra Yantramanav GCS
            </span>
          </div>
        </header>

        {/* Scrollable Content (Mission & Drone Details) */}
        <div className="flex-1 overflow-y-auto hide-scrollbar">
          <MissionDetails />
          <DroneDetails />
        </div>
      </div>

      {/* Right Panel: Map View (Undisturbed, full height) */}
      <div className="flex flex-col w-[50vw] h-svh">
        <MapDetails />
      </div>
    </main>
  );
}

export default App;
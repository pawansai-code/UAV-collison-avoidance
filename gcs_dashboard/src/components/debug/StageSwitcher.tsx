import { useMissionStore } from "../../stores/useMissionStore";
import { MissionStage } from "../../types/stage";

interface StageSwitcherProps {
  currentStage?: MissionStage;
  onStageChange?: (stage: MissionStage) => void;
  className?: string;
}

export default function StageSwitcher({
  currentStage: propStage,
  onStageChange,
  className = "",
}: StageSwitcherProps = {}) {
  const storeStage = useMissionStore((s) => s.stage);
  const setStage = useMissionStore((s) => s.setStage);
  const missionStatus = useMissionStore((s) => s.missionStatus);

  const activeStage = propStage ?? storeStage;

  const handleStageClick = (stage: MissionStage) => {
    if (onStageChange) {
      onStageChange(stage);
    } else {
      setStage(stage);
    }
  };

  return (
    <div
      className={`flex flex-wrap items-center gap-1.5 p-2 mb-4 bg-slate-100 rounded-none text-xs font-medium text-slate-600 ${className}`}
    >
      <span className="font-semibold text-slate-700 mr-1">Stage Switcher:</span>
      {[
        { id: MissionStage.PREVIEW, label: "0 (Setup)" },
        { id: MissionStage.SURVEY, label: "1 (Survey)" },
        { id: MissionStage.DELIVERY, label: "2 (Delivery)" },
        { id: MissionStage.REPORT, label: "3 (Report)" },
      ].map((st) => (
        <button
          key={st.id}
          type="button"
          onClick={() => handleStageClick(st.id)}
          className={`px-2.5 py-1 rounded-none text-xs transition-colors cursor-pointer ${
            activeStage === st.id
              ? "bg-blue-600 text-white font-bold shadow-xs"
              : "bg-white text-slate-700 hover:bg-slate-200 border border-slate-200"
          }`}
        >
          {st.label}
        </button>
      ))}

      {activeStage === MissionStage.REPORT && (
        <button
          type="button"
          onClick={() =>
            useMissionStore.setState({
              missionStatus:
                missionStatus === "aborted" ? "succeeded" : "aborted",
            })
          }
          className={`ml-2 px-2 py-1 rounded-none text-xs border cursor-pointer font-medium ${
            missionStatus === "aborted"
              ? "bg-red-100 text-red-800 border-red-300"
              : "bg-emerald-100 text-emerald-800 border-emerald-300"
          }`}
        >
          {missionStatus === "aborted"
            ? "Status: Aborted (RTH active)"
            : "Status: Normal (RTH hidden)"}
        </button>
      )}
    </div>
  );
}

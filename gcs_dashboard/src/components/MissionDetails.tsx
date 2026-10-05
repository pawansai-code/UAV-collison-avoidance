import { useMissionStore } from "../stores/useMissionStore";
import { MissionStage } from "../types/stage";
import SectionHeader, {
  type HeaderActionButton,
} from "./ui/SectionHeader";
import StageSwitcher from "./debug/StageSwitcher";
import MissionSetup from "./mission/MissionSetup";

interface MissionDetailsProps {
  stageOverride?: MissionStage;
  actionButtonOverride?: HeaderActionButton;
}

export default function MissionDetails({
  stageOverride,
  actionButtonOverride,
}: MissionDetailsProps = {}) {
  const storeStage = useMissionStore((s) => s.stage);
  const setStage = useMissionStore((s) => s.setStage);
  const abortMission = useMissionStore((s) => s.abortMission);
  const resetMission = useMissionStore((s) => s.resetMission);
  const missionStatus = useMissionStore((s) => s.missionStatus);

  const currentStage = stageOverride ?? storeStage;

  // Handler to reset view and transition back to setup for another mission
  const handleResetAndUpload = () => {
    resetMission();
  };

  // Title mapped by stage: 0 -> MISSION SETUP, 1 & 2 -> MISSION STATUS, 3 -> MISSION REPORT
  const getMissionTitle = (stage: MissionStage): string => {
    switch (stage) {
      case MissionStage.PREVIEW:
        return "MISSION SETUP";
      case MissionStage.SURVEY:
      case MissionStage.DELIVERY:
        return "MISSION STATUS";
      case MissionStage.REPORT:
        return "MISSION REPORT";
      default:
        return "MISSION SETUP";
    }
  };

  // Button mapped by stage if not overridden
  const getDefaultActionButton = (
    stage: MissionStage
  ): HeaderActionButton | undefined => {
    switch (stage) {
      case MissionStage.PREVIEW:
        return {
          label: "RESET & UPLOAD MISSION",
          variant: "primary",
          onClick: handleResetAndUpload,
        };
      case MissionStage.SURVEY:
        return {
          label: "MISSION ABORT",
          variant: "danger",
          onClick: () => {
            console.log("Stage 1 - MISSION ABORT clicked");
            abortMission();
          },
        };
      case MissionStage.DELIVERY:
        return {
          label: "MISSION ABORT",
          variant: "danger",
          onClick: () => {
            console.log("Stage 2 - MISSION ABORT clicked");
            abortMission();
          },
        };
      case MissionStage.REPORT:
        // When aborted midflight, primary action is RETURN TO HOME
        if (missionStatus === "aborted") {
          return {
            label: "RETURN TO HOME",
            variant: "success",
            onClick: () => {
              console.log("Stage 3 (Aborted Midflight) - RETURN TO HOME clicked");
            },
          };
        }
        // When normal completed, primary action is RESET & UPLOAD MISSION
        return {
          label: "RESET & UPLOAD MISSION",
          variant: "primary",
          onClick: handleResetAndUpload,
        };
      default:
        return undefined;
    }
  };

  const actionButton = actionButtonOverride ?? getDefaultActionButton(currentStage);

  return (
    <section className="shrink-0 p-4">
      <SectionHeader
        title={getMissionTitle(currentStage)}
        actionButton={actionButton}
      >
        {/* If aborted in Stage 3, provide RESET & UPLOAD MISSION beside RETURN TO HOME */}
        {currentStage === MissionStage.REPORT && missionStatus === "aborted" && (
          <button
            type="button"
            onClick={handleResetAndUpload}
            className="cursor-pointer px-5 py-2 rounded-none text-xs font-bold uppercase tracking-wider transition-colors shadow-xs bg-slate-200 hover:bg-slate-300 active:bg-slate-400 text-slate-800"
          >
            RESET & UPLOAD MISSION
          </button>
        )}
      </SectionHeader>

      {/* Stage Switcher Controls (Debug) */}
      <StageSwitcher currentStage={currentStage} onStageChange={setStage} />

      {/* Stage 0 (Setup): Mission Setup Card with Drone Count & KML Uploader */}
      {currentStage === MissionStage.PREVIEW && <MissionSetup />}

      {/* Stage 3 (Report): Reset View & Upload Another Mission Action Card */}
      {/* {currentStage === MissionStage.REPORT && (
        <div className="mb-4 p-4 bg-white border border-slate-200 rounded-xl shadow-2xs flex flex-col gap-3">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wide">
                Mission Report & Post-Flight
              </h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Current status:{" "}
                <span
                  className={`font-semibold uppercase ${missionStatus === "aborted"
                      ? "text-red-600"
                      : missionStatus === "succeeded"
                        ? "text-emerald-600"
                        : "text-blue-600"
                    }`}
                >
                  {missionStatus}
                </span>
                . Reset view to clear reports and upload a new mission file.
              </p>
            </div>
            <button
              type="button"
              onClick={handleResetAndUpload}
              className="cursor-pointer shrink-0 inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 active:bg-blue-800 text-white text-xs font-bold uppercase tracking-wider transition-all shadow-xs"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                className="w-4 h-4"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                />
              </svg>
              Reset View & Upload Another Mission
            </button>
          </div>
        </div>
      )} */}
    </section>
  );
}




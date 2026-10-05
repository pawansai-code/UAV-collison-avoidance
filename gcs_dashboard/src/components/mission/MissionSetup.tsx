import React, { useRef, useState, useEffect } from "react";
import { useFleetStore } from "../../stores/useFleetStore";
import { useMissionStore } from "../../stores/useMissionStore";

interface MissionSetupProps {
  className?: string;
}

export default function MissionSetup({ className = "" }: MissionSetupProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const droneCount = useFleetStore((s) => s.droneCount);
  const increaseDroneCount = useFleetStore((s) => s.increaseDroneCount);
  const decreaseDroneCount = useFleetStore((s) => s.decreaseDroneCount);

  const fov = useMissionStore((s) => s.fov);
  const setFov = useMissionStore((s) => s.setFov);
  const [fovInput, setFovInput] = useState<string>(String(fov));

  useEffect(() => {
    setFovInput(String(fov));
  }, [fov]);

  const handleFovChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFovInput(e.target.value);
  };

  const handleFovBlur = () => {
    const parsed = parseFloat(fovInput);
    if (isNaN(parsed)) {
      setFovInput(String(fov));
      return;
    }
    const clamped = Math.max(10, Math.min(170, Math.round(parsed)));
    setFov(clamped);
    setFovInput(String(clamped));
  };

  const handleFovKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      (e.target as HTMLInputElement).blur();
    }
  };

  const file = useMissionStore((s) => s.file);
  const loadingFile = useMissionStore((s) => s.loadingFile);
  const loadKmlFile = useMissionStore((s) => s.loadKmlFile);
  const clearFile = useMissionStore((s) => s.clearFile);
  const fileError = useMissionStore((s) => s.fileError);
  const planError = useMissionStore((s) => s.planError);
  const missionError = useMissionStore((s) => s.missionError);
  const missionStatus = useMissionStore((s) => s.missionStatus);
  const startMission = useMissionStore((s) => s.startMission);

  const handleStartMission = () => {
    startMission();
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      await loadKmlFile(selectedFile);
    }
    e.target.value = "";
  };

  const handleSelectClick = () => {
    fileInputRef.current?.click();
  };

  const handleLoadTestMission = async () => {
    try {
      const response = await fetch("/test_mission.kml");
      const blob = await response.blob();
      const testFile = new File([blob], "test_mission.kml", {
        type: "application/vnd.google-earth.kml+xml",
      });
      await loadKmlFile(testFile);
    } catch (err) {
      console.error("Failed to load test_mission.kml", err);
    }
  };

  return (
    <div
      className={`border border-slate-200 bg-white rounded-none shadow-2xs p-5 mb-4 ${className}`}
    >
      {/* Hidden native file input */}
      <input
        ref={fileInputRef}
        type="file"
        accept=".kml"
        onChange={handleFileChange}
        className="hidden"
      />

      {loadingFile ? (
        /* State 2: Loading (matches 2Loading.png) */
        <div className="flex flex-col gap-2">
          <div className="flex flex-col gap-0.5">
            <label className="text-xs font-bold uppercase tracking-wider text-slate-700">
              Upload Mission File (KML)
            </label>
            <span className="text-xs text-slate-400">
              Parsing boundary coordinates and geometry...
            </span>
          </div>
          <div className="w-full h-12 bg-slate-50 border border-slate-200 rounded-none flex items-center justify-center gap-3">
            <svg
              className="animate-spin h-5 w-5 text-blue-600"
              xmlns="http://www.w3.org/2000/svg"
              fill="none"
              viewBox="0 0 24 24"
            >
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="4"
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
              />
            </svg>
            <span className="text-sm font-medium text-slate-600">Loading...</span>
          </div>
        </div>
      ) : file ? (
        /* State 3: File Selected (matches 3file_selected.png) */
        <div className="flex flex-col gap-2">
          <div className="flex flex-col gap-0.5">
            <label className="text-xs font-bold uppercase tracking-wider text-slate-700">
              Upload Mission File (KML)
            </label>
            <span className="text-xs text-slate-400">
              Boundary file loaded and ready for flight planning
            </span>
          </div>
          <div className="flex items-center gap-3">
            <div className="flex-1 h-11 px-3 bg-slate-50 border border-slate-200 rounded-none flex items-center justify-between shadow-2xs">
              <span className="text-sm font-medium text-slate-800 truncate mr-2 select-all">
                {file.name}
              </span>
              <button
                type="button"
                onClick={clearFile}
                title="Clear selected file"
                className="cursor-pointer shrink-0 w-5 h-5 rounded-full bg-slate-300 hover:bg-slate-400 active:bg-slate-500 text-white flex items-center justify-center transition-colors"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  className="w-3.5 h-3.5"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                >
                  <path
                    fillRule="evenodd"
                    d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"
                    clipRule="evenodd"
                  />
                </svg>
              </button>
            </div>
            <button
              type="button"
              onClick={handleStartMission}
              disabled={missionStatus === "running"}
              className="cursor-pointer shrink-0 px-6 h-11 bg-blue-600 hover:bg-blue-700 active:bg-blue-800 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-bold uppercase tracking-wider rounded-none shadow-xs transition-colors"
            >
              Start Mission
            </button>
          </div>
        </div>
      ) : (
        /* State 1: Initial Upload Form with Drone Count (matches 1upload.png) */
        <div className="flex flex-col gap-4">
          {/* Drone Count Row */}
          <div className="flex items-center justify-between gap-4 pb-3 border-b border-slate-100">
            <div className="flex flex-col gap-0.5">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-700">
                Drone Count
              </span>
              <span className="text-xs text-slate-400">
                Configure total active drones in fleet partition
              </span>
            </div>
            <div className="w-48 h-10 border border-slate-300 rounded-none flex items-center bg-white shadow-2xs overflow-hidden shrink-0">
              <span className="flex-1 text-center font-bold text-slate-800 text-sm select-none">
                {droneCount}
              </span>
              <div className="w-\[1px\] h-6 bg-slate-200" />
              <button
                type="button"
                onClick={increaseDroneCount}
                title="Increase drone count"
                className="cursor-pointer w-10 h-full flex items-center justify-center text-slate-500 hover:text-blue-600 hover:bg-slate-50 active:bg-slate-100 transition-colors"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  className="w-4 h-4"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                >
                  <path
                    fillRule="evenodd"
                    d="M14.707 12.707a1 1 0 01-1.414 0L10 9.414l-3.293 3.293a1 1 0 01-1.414-1.414l4-4a1 1 0 011.414 0l4 4a1 1 0 010 1.414z"
                    clipRule="evenodd"
                  />
                </svg>
              </button>
              <div className="w-\[1px\] h-6 bg-slate-200" />
              <button
                type="button"
                onClick={decreaseDroneCount}
                disabled={droneCount <= 1}
                title="Decrease drone count"
                className="cursor-pointer w-10 h-full flex items-center justify-center text-slate-500 hover:text-blue-600 hover:bg-slate-50 active:bg-slate-100 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  className="w-4 h-4"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                >
                  <path
                    fillRule="evenodd"
                    d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z"
                    clipRule="evenodd"
                  />
                </svg>
              </button>
            </div>
          </div>

          {/* Field of View (FOV) Row */}
          <div className="flex items-center justify-between gap-4 pb-3 border-b border-slate-100">
            <div className="flex flex-col gap-0.5">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-700">
                Field of View (FOV)
              </span>
              <span className="text-xs text-slate-400">
                Configure camera horizontal FOV for survey track spacing
              </span>
            </div>
            <div className="w-48 h-10 border border-slate-300 rounded-none flex items-center bg-white shadow-2xs overflow-hidden shrink-0 px-3 focus-within:border-blue-500 focus-within:ring-1 focus-within:ring-blue-500 transition-colors">
              <input
                type="number"
                min={10}
                max={170}
                step={1}
                value={fovInput}
                onChange={handleFovChange}
                onBlur={handleFovBlur}
                onKeyDown={handleFovKeyDown}
                className="w-full text-center font-bold text-slate-800 text-sm focus:outline-none [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
                aria-label="Camera Field of View"
              />
              <span className="text-slate-400 text-sm font-semibold select-none ml-1">°</span>
            </div>
          </div>

          {/* Upload Mission Row */}
          <div className="flex items-center justify-between gap-4 pt-1">
            <div className="flex flex-col gap-0.5">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-700">
                Upload Mission
              </span>
              <span className="text-xs text-slate-400">
                Upload .kml file containing survey boundary
              </span>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleLoadTestMission}
                className="cursor-pointer shrink-0 px-3 h-10 bg-slate-100 hover:bg-slate-200 active:bg-slate-300 text-slate-700 text-xs font-semibold rounded-none border border-slate-300 shadow-2xs transition-colors"
                title="Load public/test_mission.kml"
              >
                Load Test KML
              </button>
              <button
                type="button"
                onClick={handleSelectClick}
                className="cursor-pointer shrink-0 px-6 h-10 bg-blue-600 hover:bg-blue-700 active:bg-blue-800 text-white text-xs font-bold uppercase tracking-wider rounded-none shadow-xs transition-colors"
              >
                Select Mission File
              </button>
            </div>
          </div>
        </div>
      )}

      {(fileError || planError || missionError) && (
        <p className="mt-3 text-xs font-medium text-red-600 bg-red-50 p-2 rounded-none border border-red-200">
          {fileError || planError || missionError}
        </p>
      )}
    </div>
  );
}

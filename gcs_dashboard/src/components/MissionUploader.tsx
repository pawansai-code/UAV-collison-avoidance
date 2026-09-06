import {
  useMission,
} from "../hooks/useMission";

import {
  useMissionFile,
} from "../hooks/useMissionFile";

import MissionMap from "./MissionMap";

export default function MissionUploader() {

  const {
    file,
    boundary,
    error: fileError,
    loading,
    selectFile,
    // clear,
  } = useMissionFile();

  const {
    status,
    feedback,
    result,
    error: missionError,
    start,
    cancel,
  } = useMission();

  const handleFileChange =
    async (
      event: React.ChangeEvent<HTMLInputElement>
    ): Promise<void> => {

      const selectedFile = event.target.files?.[0];

      if (!selectedFile) {
        return;
      }

      await selectFile(selectedFile);
    };

  const handleStartMission =
    (): void => {

      if (!boundaryPoints) {
        return;
      }

      start({
        mission_id: file?.name ?? "mission",
        boundary: boundaryPoints
      });
    };

  const missionRunning = (status === "running");

  const boundaryPoints = boundary
    ? boundary.geometry.type === "Polygon"
      ? boundary.geometry.coordinates[0].map(
          ([longitude, latitude]) => ({ latitude, longitude })
        )
      : boundary.geometry.coordinates[0][0].map(
          ([longitude, latitude]) => ({ latitude, longitude })
        )
    : undefined;

  return (
    <div>

      <h2>
        Mission
      </h2>

      <input
        type="file"
        accept=".kml"
        onChange={
          handleFileChange
        }
        disabled={
          missionRunning
        }
      />

      {loading && (
        <p>
          Loading mission...
        </p>
      )}

      {fileError && (
        <p>
          {fileError}
        </p>
      )}

      {file && (
        <p>
          Selected:
          {" "}
          {file.name}
        </p>
      )}

      {boundary && boundaryPoints && (
        <MissionMap
          boundary={boundary}
        />
      )}

      {boundary && !missionRunning && (
        <button
          onClick={
            handleStartMission
          }
        >
          Start Mission
        </button>
      )}

      {missionRunning && (
        <button
          onClick={cancel}
        >
          Cancel Mission
        </button>
      )}

      {feedback && (
        <div>

          <p>
            Progress:
            {" "}
            {feedback.progress}%
          </p>

          <p>
            State:
            {" "}
            {feedback.state}
          </p>

          <p>
            Task:
            {" "}
            {feedback.current_task}
          </p>

        </div>
      )}

      {result && (
        <p>
          {result.message}
        </p>
      )}

      {missionError && (
        <p>
          {missionError}
        </p>
      )}

    </div>
  );
}